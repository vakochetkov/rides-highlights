"""Run each selector independently inside the same short road window. No hour-wide winners."""
import json, secrets, sys, time
from blind_source import OUT, ROOT, DURATION, prepare

CUT=12
METHODS={
    'ride':'RideHighlights · visual',
    'classic':'Butterfly · classic CV',
    'dml':'Butterfly · DirectML CLIP adapter',
    'turn':'Ride Storyteller · GPX turns only',
    'speed':'GoPro POV · GPX speed only',
    'prompt':'AI-autoedit · prompts reference only',
    'smooth':'Custom smooth riding · GPX + Butterfly features',
}


def anchor(rows,offset):
    if not rows:return None
    best=max(rows,key=lambda r:r['score'])
    pos=best['sec']-offset
    if not 0<=pos<DURATION:raise ValueError('Event outside test road')
    return min(DURATION-CUT,max(0.,pos-CUT/2))


def frame_start(start):
    if start is None:return None
    frame=round(30*start)
    if not 0<=frame<=(DURATION-CUT)*30:raise ValueError('Out of bounds cut')
    return frame


def score(rounds):
    sys.path.insert(0,str(ROOT/'runtime/butterfly/src'))
    sys.path.append(str(ROOT/'.vision/Lib/site-packages'))
    import numpy as np
    from butterfly import cli, config
    from butterfly_dml import DirectML
    from hour_vision import embed,rank_vectors
    from specialists import turns,pov,prompt_baseline,blocks
    from union_review import smooth_windows
    from launches import TELEMETRY
    config.apply_preset('bike')
    model=DirectML(config)
    paired=np.loadtxt(TELEMETRY/'estimated-pairs.csv',delimiter=',',skiprows=1)
    for road in rounds:
        path=OUT/road['file'];lo=road['offset'];hi=lo+DURATION
        runs=list(blocks(lo,hi))
        if len(runs)!=1 or runs[0][-1,0]-runs[0][0,0]<DURATION-5:
            raise ValueError('Require a single continuous GPX block for each road')
        picks={};timings={}
        def record(name,start,when):
            picks[name]=frame_start(start);timings[name]=round(time.perf_counter()-when,3)
            print(path.name,name,picks[name],timings[name],flush=True)
        when=time.perf_counter()
        vectors=embed(path,DURATION,model.model)
        ride=rank_vectors(vectors,1,CUT)
        record('ride',ride[0]['start'] if ride else None,when)
        for name,scorer in [('classic',None),('dml',model)]:
            when=time.perf_counter()
            clip=cli.analyse_clip(path,scorer,OUT/'cache',name,refresh=True)
            if abs(clip.duration-DURATION)>.1:raise ValueError('Wrong duration')
            cli.score_folder([clip]);choices=cli.select([clip],[CUT],photos='off',slowmo=False)
            record(name,choices[0].start if choices else None,when)
            if name=='dml':
                when=time.perf_counter()
                candidates=smooth_windows(clip.feats,paired[(paired[:,0]>=lo)&(paired[:,0]<hi)],lo,DURATION)
                record('smooth',anchor(candidates,lo),when)
        for name,search in [('turn',lambda:turns(lo,hi,25)),('speed',lambda:pov(lo,hi,path)),
                            ('prompt',lambda:prompt_baseline(vectors,lo))]:
            when=time.perf_counter();record(name,anchor(search(),lo),when)
        road.update(picks=picks,seconds=timings)
    return rounds


def order():
    file=OUT/'codes.json'
    if file.exists():
        keys=json.loads(file.read_text())
        if sorted(keys)!=sorted(METHODS):raise ValueError('Unexpected blind code map')
    else:
        keys=list(METHODS);secrets.SystemRandom().shuffle(keys)
        file.write_text(json.dumps(keys))
    return keys


def page():
    import hashlib
    rounds=json.loads((OUT/'analysis.json').read_text())
    keys=order()
    data={'duration':DURATION,'cut':CUT,'rounds':[
        dict(file=r['file'],offset=r['offset'],starts=[r['picks'][k] for k in keys]) for r in rounds],
        'names':[METHODS[k] for k in keys]}
    inputs=[r['sha256'] for r in rounds]
    version=hashlib.sha256(json.dumps([inputs,data]).encode()).hexdigest()[:16]
    data['version']='blind-'+version
    html=(ROOT/'blind.template.html').read_text(encoding='utf8')
    (OUT/'Compare.html').write_text(html.replace('/*DATA*/',json.dumps(data).replace('<','\\u003c')),encoding='utf8')


if __name__=='__main__':
    if '--page-only' not in sys.argv:
        analysis=score(prepare())
        (OUT/'analysis.json').write_text(json.dumps(analysis,indent=2))
    if '--score-only' not in sys.argv:page()
