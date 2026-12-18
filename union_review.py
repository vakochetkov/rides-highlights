"""Stable July comparison, union CSVs, and a full-day review including every prior source range."""
import csv,json,sys,time
from pathlib import Path
import numpy as np
from hour_trial import OUT as HOUR, ROOT, START, VIDEO, SOURCE
from review_reels import render, results
from specialists import OUT, distinct

NEW=['Storyteller','POV','Touring prompts','Smooth roads']
LABELS=['RideHighlights','Butterfly classic','Butterfly DML','Ride Storyteller · turns',
        'GoPro POV · speed','AI-autoedit prompts · reference','Smooth riding · custom']


def smooth():
    # A separate riding profile. Prefer sustained low jitter while moving, not static frames.
    from launches import TELEMETRY
    f,=(HOUR/'input/.butterfly/cache').glob('*dml-clip-bike.npz')
    with np.load(f) as data:
        features={k:data['f_'+k] for k in ('camera_shake','sharpness','aesthetic')}
    x=np.loadtxt(TELEMETRY/'estimated-pairs.csv',delimiter=',',skiprows=1)
    return distinct(smooth_windows(features,x,START,3600),gap=90)


def smooth_windows(features,x,origin,duration):
    rows=[]
    for i in range(0,duration-11,2):
        center=origin+i+6
        w=x[(x[:,0]>=center-6)&(x[:,0]<=center+6)]
        if len(w)<7 or np.ptp(w[:,1]) or np.ptp(w[:,0])<9 or np.max(np.diff(w[:,0]))>3.1 or np.min(w[:,2])<45:continue
        sl=slice(i*10,(i+12)*10)
        shake=float(np.percentile(features['camera_shake'][sl],90))
        sharp=float(np.median(features['sharpness'][sl]))
        aesthetic=float(np.mean(features['aesthetic'][sl]))
        rows.append(dict(sec=center,label='Smooth riding?',score=float(-np.log(.001+shake)+.22*np.log(1+sharp)+12*aesthetic)))
    return rows


def export(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows((round(r['start'],3),round(r['end'],3),r['label']) for r in rows)


def merge(rows):
    groups=[]
    for r in sorted(rows,key=lambda x:x['start']):
        if not groups or r['start']>groups[-1]['end']:
            groups.append(dict(start=r['start'],end=r['end'],labels=[],ids=[]))
        g=groups[-1];g['end']=max(g['end'],r['end']);g['ids'].append(r['id'])
        if r['label'] not in g['labels']:g['labels'].append(r['label'])
    return [dict(**g,label=' / '.join(g['labels'])) for g in groups]


def row(group,a,b,label,file):
    a,b=round(a,3),round(b,3)
    import os
    return dict(group=group,start=a,end=b,label=label,preview=Path(os.path.relpath(file,OUT)).as_posix(),
                id=f'{group}-{round(a*1000)}-{round(b*1000)}')


def compare(do_render):
    runs=results()
    for name in NEW:
        if name=='Smooth roads':
            start=time.perf_counter();picks=smooth();elapsed=round(time.perf_counter()-start,3)
            (OUT/(name+'.json')).write_text(json.dumps(dict(picks=picks,seconds=elapsed)))
        else:
            data=json.loads((OUT/(name+'.json')).read_text());picks=data['picks'];elapsed=data['seconds']
        if len(picks)!=8:raise ValueError(f'{name}: expected eight real candidates')
        rows=[dict(start=round(r['sec']-START-6,3),end=round(r['sec']-START+6,3),label=r['label']) for r in picks]
        runs.append(dict(name=name,picks=rows,seconds=elapsed))
        if do_render:render(VIDEO,OUT,name,rows)
    shots=[];reels=[]
    for i,run in enumerate(runs):
        letter=chr(65+i);name=run['name'];base=HOUR if i<3 else OUT
        reel=base/(name+'.mp4')
        if not reel.is_file():raise FileNotFoundError(reel)
        entries=[row(letter,START+r['start'],START+r['end'],r['label'],base/(name+' parts')/f'{j:02d}.mp4') for j,r in enumerate(run['picks'])]
        export(OUT/(letter+'.csv'),entries);shots+=entries
        reels.append(dict(letter=letter,method=LABELS[i],seconds=run['seconds'],file=('../hour/' if i<3 else '')+reel.name))
    (OUT/'hour.json').write_text(json.dumps(dict(reels=reels,shots=shots),indent=2),encoding='utf8')
    united=merge(shots);export(OUT/'Joined hour.csv',united)
    print('Combined hour',len(shots),'to',len(united),sum(r['end']-r['start'] for r in united),'s',flush=True)
    if do_render:
        render(VIDEO,OUT,'Joined hour',[dict(start=r['start']-START,end=r['end']-START) for r in united])
        original_three(shots)


def original_three(shots):
    united=merge([r for r in shots if r['group'] in ('A','B','C')])
    export(OUT/'Original three.csv',united)
    render(VIDEO,OUT,'Original three',[dict(start=r['start']-START,end=r['end']-START) for r in united])


def archive():
    rows=[]
    for r in json.loads((ROOT/'library/ranges.json').read_text(encoding='utf8')):
        rows.append(row('Library',r['start'],r['end'],' / '.join(r['labels']),ROOT/'library'/r['preview']))
    for i,r in enumerate(json.loads((ROOT/'launches/picks.json').read_text())):
        rows.append(row('Pulls',r['start'],r['end'],'Low-speed pull?',ROOT/'launches/Rolling pulls parts'/f'{i:02d}.mp4'))
    # Keep four additional raw visual picks that fell outside the earlier 8-shot comparison.
    old=json.loads((HOUR/'RideHighlights.json').read_text())['picks']
    for i,r in enumerate(sorted(old,key=lambda r:-r['score'])[8:]):
        rows.append(row('Reserve',START+r['start'],START+r['end'],r['label'],OUT/'Reserve parts'/f'{i:02d}.mp4'))
    return rows


def page():
    data=json.loads((OUT/'hour.json').read_text(encoding='utf8'));rows=data['shots']+archive()
    extras=json.loads((OUT/'extras.json').read_text(encoding='utf8'))
    for i,r in enumerate(extras):rows.append(row(r['group'],r['start'],r['end'],r['label'],OUT/'Discoveries parts'/f'{i:02d}.mp4'))
    for r in rows:
        if not (OUT/r['preview']).is_file():raise FileNotFoundError(r['preview'])
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate key')
    rows.sort(key=lambda x:x['start']);united=merge(rows)
    export(OUT/'All suggestions.csv',united)
    (OUT/'ranges.json').write_text(json.dumps(united,indent=2),encoding='utf8')
    payload=json.dumps(dict(reels=data['reels'],rows=rows)).replace('<','\\u003c')
    (OUT/'Review.html').write_text((ROOT/'union.template.html').read_text(encoding='utf8').replace('/*DATA*/',payload),encoding='utf8')
    print(len(rows),'review items;',len(united),'ranges',sum(r['end']-r['start'] for r in united),'seconds')

if __name__=='__main__':
    if '--render' in sys.argv:
        compare(True)
        reserve=[dict(start=r['start']-START,end=r['end']-START) for r in archive() if r['group']=='Reserve']
        render(VIDEO,OUT,'Reserve',reserve)
    else:page()
