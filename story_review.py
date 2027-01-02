"""Chronological ride diary and a separate, unprompted manual marking window."""
from collections import Counter
from pathlib import Path
import json
import cv2
import numpy as np
from premiere import xml
from recovery_motion import folder
from recovery_review import DAYS, SUBJECTS as RECOVERY
from trip_source import ROOT, blocks
from trip_rank import camera_spans, METHODS
from trip_report import export, thumbs

OUT = ROOT / 'story'
CATEGORIES = ('Diary & stops','People & encounters','Riding & action','Roads & scenery','Places')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def role(r):
    k = r['method'].removeprefix('extra-')
    title = r['title'].lower()
    if k in {'edge','anchor','fuel','stop'} or any(x in title for x in
            ('hotel','stop','departure','arrival','courtyard','pulling out','opening ·','gearing up','luggage','parking lot','forecourt','bay','pulling in out')):
        return CATEGORIES[0]
    if k == 'rider' or 'rider' in title and 'passing' not in title:
        return CATEGORIES[1]
    if any(x in title for x in ('bridge','tower','domes','church','village','landmark','overpass','town square')):
        return CATEGORIES[4]
    if k in {'pass','traffic','speed','pull','roll','motion','winding','turn'} or title in {'passing','traffic','restart'}:
        return CATEGORIES[2]
    return CATEGORIES[3]


def decorate(r, recovered=False):
    result = dict(r)
    if recovered:
        result['method'] = 'extra-' + r['method']
    result['subject'] = role(result)
    if not recovered:
        result['note'] = r.get('note') or next((x.get('note') for x in r['choices'] if x['method']==r['method']),None) or 'Earlier deep review'
    return result


def priority(r):
    """Choose from the existing wider pool, not a fixed number per time bin."""
    method = r['method'].removeprefix('extra-')
    base = {'pull':5,'roll':4.7,'rider':4.8,'pass':4.3,'winding':4.5,'turn':3.6,'sweep':3.5,
            'tour':3.3,'traffic':2.9,'curve':2.65,'sky':3,'view':2.7,'speed':2.6,'smooth':2.1,
            'ride':2.2,'motion':2.1,'relief':2.1}.get(method,1.)
    if r['title'] in ('Stop','Restart','Passing','Dirt','Possible gravel','Nature','Town square'):
        base += 1.3
    return base + .65*min(3,r['families']-1)


def assemble(rows, seconds):
    """Never trade a previous pick or inspected ending for higher-scoring action."""
    kept = sorted((r for r in rows if r['tier']==0), key=lambda r:r['a'])
    if not kept or any(p['b']>q['a'] for p,q in zip(kept,kept[1:])):
        raise ValueError('Missing or overlapping story anchors')
    first,last = kept[0]['a'],kept[-1]['b']
    pool = [r for r in rows if r['tier']==1 and first<=r['a'] and r['b']<=last
            and r['method']!='extra-fuel' and not any(r['a']<p['b'] and p['a']<r['b'] for p in kept)]
    budget = min(100, round(seconds/144))  # about 100 choices per four hours; a ceiling, not a quota
    repeats = Counter()
    while pool:
        def score(r):
            return priority(r)-min(1.5,.14*repeats[r['title']])
        pick = max(pool,key=score)
        promote = len(kept)<budget and score(pick)>=3.05
        if promote:
            repeats[pick['title']] += 1
        kept.append(dict(pick,tier=0 if promote else 1))
        pool = [r for r in pool if r['a']>=pick['b'] or r['b']<=pick['a']]
    return sorted(kept,key=lambda r:r['a'])


def spans_for(meta):
    path=Path(meta['path']); stat=path.stat()
    if stat.st_size!=meta['bytes'] or stat.st_mtime_ns!=meta['mtime']:
        raise ValueError('Changed original: '+path.name)
    with np.load(ROOT/'rides'/path.name/'index.npz') as index:
        return camera_spans(index,meta['duration'])


def anchors(dest,src,meta,spans):
    path=dest/'anchors.json'
    if not path.exists():return []
    rows=[]
    for a,b,title in read(path):
        t=(a+b)/2
        tile=next(x for x in blocks(meta['duration']) if x['lo']<=t<x['hi'])
        lo,hi=next((lo,hi) for lo,hi in spans if lo<=a<b<=hi)
        rows.append(dict(a=a,b=b,t=t,tier=0,title=title,method='anchor',subject=CATEGORIES[0],choices=[],
            note='Additional diary scene · local visual inspection',families=1,origin=tile['start'],
            left=max(lo,tile['start']),right=min(hi,tile['end']),file=str(src/tile['file'])))
    thumbs(dest,rows)
    for r in rows:r['file']=Path(r['file']).name
    return rows


def day_report(day):
    src=folder(day);dest=OUT/day;dest.mkdir(parents=True,exist_ok=True)
    meta=read(src/'source.json');spans=spans_for(meta)
    original=read(src/'moments.json');extra=read(ROOT/'recovery'/day/'review.json')
    if original['file']!=extra['file'] or original['file']!=Path(meta['path']).name:raise ValueError(day)
    rows=anchors(dest,src,meta,spans)
    for batch,ref,recovered in ((original,src,False),(extra,ROOT/'recovery'/day,True)):
        for r in batch['rows']:
            if r['tier']>1:continue
            item=decorate(r,recovered)
            item['thumb']=f'../../{ref.parent.name}/{day}/'+r['thumb']
            item['choices']=[decorate(dict(c,choices=[]),recovered) for c in r['choices']]
            rows.append(item)
    rows=assemble(rows,meta['duration'])
    for r in rows:
        if not (src/r['file']).is_file() or not (dest/r['thumb']).is_file():raise ValueError(r['title'])
        for choice in [r]+r['choices']:
            a,b=choice['a'],choice['b']
            if not r['left']<=a<b<=r['right'] or not any(lo-.001<=a<b<=hi+.001 for lo,hi in spans):raise ValueError(choice)
    d=dict(day=day,base=f'../{src.parent.name}/{day}/',file=original['file'],seconds=meta['duration'],gps=original['gps'],
           xml=True,xmlFile='Story.xml',rows=rows,description='Previous picks, additions, inspected endings and further candidates ranked by event type and corroboration. Not a finished film. ')
    cuts=[(r['a'],r['b'],r['title']) for r in rows if r['tier']==0]
    payload=xml(Path(meta['path']),meta['duration'],cuts,day+' · Ride diary')
    export(dest,d);(dest/'Story.xml').write_bytes(payload)
    print(day,len(cuts),'diary,',len(rows),'extended,',round(sum(b-a for a,b,_ in cuts),1),'seconds')
    return d


def publish(days, destination=OUT, revision=False):
    methods={**METHODS,**{'extra-'+k:(v+' · supplement','extra') for k,v in RECOVERY.items() if k!='prior'},
             'anchor':('Inspected diary scene','story')}
    data=dict(days=days,methods=methods,story=True,subjects={c:c for c in CATEGORIES},key='ride-diary-202606-v1',
              sources={d['day']:d['seconds'] for d in days},backupName='June-diary-votes.json',
              status='Chronological diary · both earlier lists together, plus new choices. End jumps to the last visible cut. Separate votes here.')
    page=(ROOT/'trip.template.html').read_text(encoding='utf8')
    if revision:
        methods['revision']=('Reviewed sequence','story')
        data.update(revision=True,key='ride-action-202606-v1',backupName='June-action-votes.json',
                    status='★ New or revised sequences. Changes only filters playback, not the full diary CSV. The earlier diary and its votes are untouched.')
        page=page.replace('<!--CHANGES-->','<label><input type="checkbox" id="changes"> ★ Changes only</label>')
        page=page.replace('<!--LINKS-->','<a href="Sound.html">Sound checks ↗</a> <a href="../story/Review.html">Earlier diary ↗</a>')
    page=page.replace('/*RANGE*/','17–21').replace('Ride review','Ride diary').replace('Moment review','Ride diary')
    page=page.replace('<!--LINKS-->','<a href="Mark.html">Manual test ↗</a>').replace('<!--SEQUENCE-->','<button id="last">End</button><label><input type="checkbox" id="auto"> Play in order</label>')
    page=page.replace('<option value="2">All discoveries</option><option value="3">First pass</option>','').replace('Shortlist</option>','Diary</option>')
    page=page.replace('<label><input type="checkbox" id="fresh">','<label hidden><input type="checkbox" id="fresh">')
    page=page.replace('shortlisted ·','in diary ·').replace('Shortlist CSV','Diary CSV')
    (destination/'Review.html').write_text(page.replace('/*DATA*/',json.dumps(data,allow_nan=False).replace('<','\\u003c')),encoding='utf8')


def marking_page():
    # Only the uninterrupted final proxy. No cut list, detector output or prior decisions.
    day='20260621';src=folder(day);meta=read(src/'source.json');tile=list(blocks(meta['duration']))[-1]
    media=src/tile['file'];origin=tile['start']
    cap=cv2.VideoCapture(str(media));length=cap.get(cv2.CAP_PROP_FRAME_COUNT)/cap.get(cv2.CAP_PROP_FPS);cap.release()
    if not 480<length<510 or not any(a<=origin<origin+length<=b for a,b in spans_for(meta)):
        raise ValueError('Manual window is not one continuous camera span')
    data=dict(day=day,key=f"mark-v1-{day}-{meta['bytes']}-{origin}-{length}",origin=origin,length=length,
              media=f'../trip/{day}/{media.name}',file=Path(meta['path']).name)
    page=(ROOT/'mark.template.html').read_text(encoding='utf8')
    OUT.mkdir(exist_ok=True)
    (OUT/'Mark.html').write_text(page.replace('/*DATA*/',json.dumps(data).replace('<','\\u003c')),encoding='utf8')
    print('Manual test',day,origin,length)


if __name__=='__main__':
    marking_page()
    publish([day_report(day) for day in DAYS])
