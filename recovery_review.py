"""Supplement, not replacement: fresh moments and the original deep shortlist on the same roads."""
from collections import Counter
from pathlib import Path
import json, sys
import numpy as np
from recovery_scan import OUT,ROOT,folder,blocks,overlap,TITLES,camera_spans
from trip_report import export,thumbs
from premiere import xml

DAYS=[f'202606{d}' for d in range(17,22)]
SUBJECTS={'curve':'Bends','sky':'Evening scenery','view':'Scenery','motion':'Motion change','roll':'Rolling acceleration',
          'pull':'Low-speed acceleration','sweep':'Bends','winding':'Linked turns','relief':'Elevation changes',
          'fuel':'Fuel stops','stop':'Other stops','prior':'Earlier shortlist'}


def choose(day,leads,edits,prior):
    # No single event budget shared between scenery and acceleration. Keep lower-scoring
    # alternate methods attached to their own section rather than adding duplicate visits.
    keep=[];counts=Counter();gps=day>='20260619'
    groups=('winding','pull','sweep','roll','relief') if gps else ('curve','sky','view','motion')
    for a,b,kind,title,note in edits:
        row=dict(a=a,b=b,t=(a+b)/2,method=kind,title=title,note=note,tier=0)
        if any(overlap(row,p) for p in prior+keep):raise ValueError(('Duplicate',row))
        keep.append(row)
        if kind=='motion':counts[kind]+=1
    pools={}
    for kind in groups:
        rows=[r for r in leads if r['method']==kind]
        if day=='20260617' and kind!='motion':rows=[r for r in rows if 7660<=r['t']<=11800]
        pools[kind]=rows
    for tier,maximum in [(0,3 if gps else 2),(1,7)]:
        for step in range(maximum):
            for k in groups:
                if counts[k]>=maximum:continue
                for r in pools[k]:
                    if any(overlap(r,q)>0 or abs(q['t']-r['t'])<(55 if tier==0 else 27) for q in keep):continue
                    keep.append(dict(r,title=TITLES[k],tier=tier));counts[k]+=1;break
    # Keep unconfirmed pump leads on the second shelf, never assert a fill-up from CLIP.
    for r in leads:
        if r['method']!='fuel' or counts['fuel']>=4:continue
        if any(overlap(r,q)>0 or abs(q['t']-r['t'])<35 for q in keep):continue
        keep.append(dict(r,title='Possible pump · check',tier=1));counts['fuel']+=1
    return sorted(keep,key=lambda r:r['a'])


def build(day):
    dest=OUT/day;src=folder(day);old=json.loads((src/'moments.json').read_text(encoding='utf8'))
    meta=json.loads((src/'source.json').read_text(encoding='utf8'));path=Path(meta['path']);base=f'../{src.parent.name}/{day}/'
    previous=[dict(r,method='prior',choices=[],tier=3,thumb='../../'+src.parent.name+'/'+day+'/'+r['thumb'],note='Earlier shortlist') for r in old['rows'] if r['tier']==0]
    parts=camera_spans(np.load(ROOT/'rides'/path.name/'index.npz'),meta['duration'])
    leads=json.loads((dest/'leads.json').read_text(encoding='utf8'));edit=dest/'edit.json'
    edits=json.loads(edit.read_text(encoding='utf8')) if edit.exists() else []
    rows=choose(day,leads,edits,previous);tiles=list(blocks(meta['duration']))
    for r in rows:
        t=r['t'];lo,hi=next((a,b) for a,b in parts if a<=r['a'] and b>=r['b'])
        tile=next(x for x in tiles if x['lo']<=t<x['hi']);r.update(left=max(lo,tile['start']),right=min(hi,tile['end']),origin=tile['start'],
            file='../../'+src.parent.name+'/'+day+'/'+tile['file'],families=1,choices=[])
        if not r['left']<=r['a']<r['b']<=r['right']:raise ValueError(r)
        for alt in leads:
            if alt['method']==r['method'] or any(x['method']==alt['method'] for x in r['choices']):continue
            if alt['method']=='fuel' and r['method'] in ('stop','motion'):continue
            if overlap(r,alt)<7 or not r['left']<=alt['a']<alt['b']<=r['right']:continue
            r['choices'].append(dict(alt,title=TITLES[alt['method']]))
    thumbs(dest,rows)
    for r in rows:r['file']=r['file'].split('/')[-1]
    result=dict(day=day,base=base,file=path.name,seconds=old['seconds'],gps=old['gps'],rows=sorted(rows+previous,key=lambda r:r['a']),
        xml=True,xmlFile='Resolve.xml',description='Supplement only. GPS days: distance-based road geometry, changes in speed and smoothed height. Video-only days: optical motion and landscape leads plus locally inspected stops. ')
    export(dest,result)
    cuts=[(r['a'],r['b'],r['title']) for r in rows if r['tier']==0]
    if path.stat().st_size!=meta['bytes'] or path.stat().st_mtime_ns!=meta['mtime']:raise ValueError('Original changed')
    (dest/'Resolve.xml').write_bytes(xml(path,meta['duration'],cuts,day+' · Additional moments'))
    print(day,len(cuts),'new',round(sum(b-a for a,b,_ in cuts),2),'seconds',len(rows),'extended',flush=True)
    (dest/'review.json').write_text(json.dumps(result,allow_nan=False),encoding='utf8')
    return result


def publish():
    days=[json.loads((OUT/day/'review.json').read_text(encoding='utf8')) for day in DAYS if (OUT/day/'review.json').exists()]
    if not days:raise ValueError('Build a day first')
    sources={d['day']:d['seconds'] for d in days};methods={k:[s,'route' if k in ('winding','sweep','relief','roll','pull') else 'visual'] for k,s in SUBJECTS.items()}
    data=dict(days=days,sources=sources,methods=methods,subjects=SUBJECTS,key='recovery-v1-202606',
              status='Additional moments only. June 17–18: video. June 19–21: estimated GPX. Earlier shortlist is separate.')
    template=(ROOT/'trip.template.html').read_text(encoding='utf8')
    template=template.replace('/*RANGE*/','17–21').replace('Moment review','Missed moments').replace('Ride review','Missed moments').replace('First pass','Earlier shortlist').replace('first pass','earlier shortlist')
    template=template.replace('<a href="../rides/Review.html">Earlier shortlist ↗</a>','<a href="../approach/Review.html">17–18 original ↗</a> <a href="../trip/Review.html">19–21 original ↗</a>')
    template=template.replace('<label><input type="checkbox" id="shared">','<label hidden><input type="checkbox" id="shared">').replace('June-17–21-votes.json','June-additions-votes.json')
    template=template.replace("r.families+' evidence families'","subject(r)").replace('Shortlist</option>','New picks</option>').replace('<option value="2">All discoveries</option>','')
    (OUT/'Review.html').write_text(template.replace('/*DATA*/',json.dumps(data,allow_nan=False).replace('<','\\u003c')),encoding='utf8')

if __name__=='__main__':
    for d in sys.argv[1:] or DAYS:build(d)
    publish()
