"""New leads outside the first deep edit. GPS and video are independent evidence paths."""
import json, sys, warnings
from collections import Counter
from pathlib import Path
import numpy as np
from recovery_motion import ROOT,OUT,blocks,folder
from route_signals import search
from trip_rank import camera_spans
from hour_vision import text

TITLES={'fuel':'At the pump','sky':'Evening light','view':'Open country','curve':'Sweeping road?',
        'motion':'Picking up pace?','sweep':'Long bend','winding':'Linked turns','pull':'Low-speed pull',
        'roll':'Rolling acceleration','relief':'Change of elevation','stop':'Roadside stop'}


def window(x,n):return np.convolve(x,np.ones(n)/n,mode='same')


def zscore(x):return (x-np.mean(x,axis=0))/(np.std(x,axis=0)+1e-7)


def timeline(src,tiles):
    vectors=[];quality=[];moving=[]
    for t in tiles:
        with np.load((src/t['file']).with_suffix('.npz')) as x:
            lo=t['lo']-t['start'];hi=round(t['hi']-t['start']);n=hi-lo
            def series(k):
                a=x[k][10*lo:10*hi];return np.pad(a,(0,10*n-len(a)),mode='edge').reshape(-1,10).mean(1)
            vectors.append(x['vectors'][lo:hi]);moving.append(series('change'))
            quality.append(np.clip(series('sharpness')/850,.15,1.)-.4*np.clip(series('camera_shake')/.12,0,1))
    return np.concatenate(vectors),np.concatenate(quality),np.concatenate(moving)


def view_scores(v):
    groups=[['a peach sunset sky over a country road','a glowing colorful sunset reflected on a wet road','a winding road at dusk with dramatic clouds'],
            ['open fields and a distant horizon on a beautiful country road','a dramatic sky above a valley with rolling hills','a view across a river from a road bridge'],
            ['leaning into a sweeping curve on a twisting forest road','winding asphalt road with a sweeping bend and trees'],
            ['a street intersection in traffic','a close-up view looking down at the motorcycle dashboard','a parked motorcycle at a gas station'],
            ['a closeup of gasoline pump hoses and nozzles','putting gasoline into an open motorcycle tank at a filling station','the rider is parked beside a fuel dispenser']]
    sim=v@text(sum(groups,[])).T
    sky,view,bend,bad,pump=[a.mean(1) for a in np.split(sim,np.cumsum(list(map(len,groups)))[:-1],axis=1)]
    # Do not subtract a negative prompt that includes the gas station itself.
    return sky-.4*bad,view-.45*bad,bend-.42*bad,pump-.5*sim[:,9]


def optical(day,tiles,n):
    y=[];exp=[]
    for t in tiles:
        with np.load((OUT/day/t['file']).with_suffix('.npz')) as m:y.extend(m['yaw']);exp.extend(m['exp'])
    def seconds(x):return np.pad(np.array(x[:n*6]),(0,max(0,n*6-len(x))),constant_values=np.nan).reshape(n,6)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        yaw=np.nanmedian(seconds(y),axis=1);e=np.nanmedian(seconds(exp),axis=1)
    # Correct persistent horizontal bias from camera placement. Penalize sparse optical support.
    pan=np.nan_to_num(np.clip(yaw-np.nanmedian(yaw),-7,7))
    sustained=window(pan,5);curve=window(abs(sustained),11)+.35*window(abs(sustained),21)
    valid=window(np.isfinite(yaw).astype(float),15)>.73
    curve[~valid]=0
    return curve,e


def changes(exp,change):
    # Treat expansion only as a movement cue. Require a sustained change, not a single shake.
    for i in range(6,len(exp)-12):
        pre=exp[i-5:i];post=exp[i+3:i+11]
        if np.isfinite(pre).sum()<4 or np.isfinite(post).sum()<6:continue
        low=np.nanmedian(pre);high=np.nanmedian(post)
        if not -.003<low<.019 or high<low+.017 or (post>low+.008).sum()<5:continue
        if np.median(change[i+3:i+11])<14:continue
        yield dict(method='motion',a=i-5,b=i+17,score=float(high-low),note='Sustained increase in optical expansion. Could also be roadside objects moving closer; no GPS speed.')


def station_windows(v,pump):
    q=text(['a gas station canopy and fuel dispensers','a petrol station forecourt and fuel price sign',
            'a busy road with passing traffic','a motorcycle dashboard and phone close up'])
    sim=v@q.T
    canopy=window(zscore(sim[:,:2].mean(1)-.45*sim[:,2:].mean(1)),5)
    action=window(zscore(pump),4)
    hits=[]
    for i in np.flatnonzero((action>1.8)&(action>=np.roll(action,1))&(action>np.roll(action,-1))):
        region=canopy[max(0,i-60):i+61]
        if (region>1.7).sum()<5:continue
        hits.append((float(i-8),float(i+10),float(action[i]+region.max())))
    return hits


def candidates(day,src,tiles,clock,duration):
    v,q,change=timeline(src,tiles);n=len(v);sky,view,bend,pump=view_scores(v)
    scene=window(zscore(view),8)+.5*window(q,10)
    if clock.get('status')=='estimated':
        rows=search(clock,duration)
        for r in rows:
            i=int((r['a']+r['b'])/2);r['score']*=np.clip(1+.11*scene[i],.65,1.35)
            r['note']+=' · GPX timing estimated'
        return rows
    curve,e=optical(day,tiles,n);moving=window(change,10)>12
    rows=list(changes(e,change));ts=np.arange(n)
    def peaks(method,score,ok,pre,post,note):
        for i in np.flatnonzero(ok&(score>=np.roll(score,1))&(score>np.roll(score,-1))):
            rows.append(dict(method=method,a=float(i-pre),b=float(i+post),score=float(score[i]),note=note))
    bend_score=window(zscore(bend),9)*.48+curve+.5*window(q,9)
    peaks('curve',bend_score,moving&(curve>1.25),13,16,'Sustained lateral motion with a road view. A head turn can mimic a bend.')
    peaks('view',scene,moving&(scene>1.05),11,12,'Landscape and open-road cues over several seconds')
    if day=='20260617':
        late=(ts>7600)&(ts<11900);light=window(zscore(sky),8)+.4*window(q,8)
        peaks('sky',light,late&moving,11,14,'Evening road, sky or reflections · local camera clock')
    # A pump, canopy and tank can be visible in different seconds at the same stop.
    # Check the whole interval before applying any road motion or shake penalty.
    for a,b,score in station_windows(v,pump):
        rows.append(dict(method='fuel',a=a,b=b,score=score,note='Forecourt and pump cues nearby · inspect the actual action before keeping.'))
    return rows


def overlap(a,b):return max(0,min(a['b'],b['b'])-max(a['a'],b['a']))


def shortlist(raw,parts,prior):
    kept=[]
    for r in sorted(raw,key=lambda x:-x['score']):
        a,b=r['a'],r['b'];center=(a+b)/2
        if not any(lo<=a and b<=hi for lo,hi in parts) or b-a>56:continue
        if any(overlap(r,p) for p in prior):continue
        if any(x['method']==r['method'] and abs(center-x['t'])<38 for x in kept):continue
        kept.append(dict(r,t=round(center,3),a=round(a,3),b=round(b,3)))
    return kept


def scan(day):
    src=folder(day);dest=OUT/day;dest.mkdir(parents=True,exist_ok=True)
    meta=json.loads((src/'source.json').read_text(encoding='utf8'));duration=meta['duration']
    clock=json.loads((src/'clock.json').read_text());old=ROOT/'rides'/Path(meta['path']).name
    parts=camera_spans(np.load(old/'index.npz'),duration)
    prior=[r for r in json.loads((src/'moments.json').read_text(encoding='utf8'))['rows'] if not r['tier']]
    raw=candidates(day,src,list(blocks(duration)),clock,duration)
    rows=shortlist(raw,parts,prior);print(day,Counter(x['method'] for x in rows),flush=True)
    (dest/'leads.json').write_text(json.dumps(rows,allow_nan=False),encoding='utf8')

if __name__=='__main__':
    for d in sys.argv[1:]:scan(d)
