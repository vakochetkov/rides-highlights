"""Optional per-recording GPX evidence. No coordinates in outputs, no inherited clock offsets."""
from datetime import datetime, timezone
from pathlib import Path
import json
import numpy as np
from gpx_pair import TRACKS, clean, reliable, speeds, distance, pair, iso
from align_clock import spans


def inspect(out,meta,idx,zone):
    day=datetime.strptime(Path(meta['path']).name[:8],'%Y%m%d').replace(tzinfo=timezone.utc)
    files=list(TRACKS.glob(f'{day.date()}*.gpx'))
    if len(files)!=1:return {'status':'no unique GPX'}
    tracks,stat=clean(files[0]);tracks=reliable(tracks,stat)
    t=idx['pts'];wall=idx['wall'];q=idx['confidence'];parts=list(spans(t,wall,q))
    base=day.timestamp()-zone*3600
    report=dict(track=files[0].name,counts=dict(stat),runs=len(tracks),clock_spans=len(parts),status='unmatched')
    if not parts or not tracks:return report
    # Quiet video windows and short GPS gaps with little net displacement provide a coarse lag cue.
    # These gaps are never used as speed observations. Avoid camera cuts and ambiguous clock reads.
    stops=[]
    for one,two in zip(tracks,tracks[1:]):
        a,b=one[-1],two[0];dt=b[0]-a[0]
        if 24<=dt<=200 and distance(a,b)<min(110,dt*1.4):stops.append((a[0]-base,b[0]-base))
    v=idx['vectors'];delta=np.clip(1-(v[:-1]*v[1:]).sum(axis=1),0,.2)
    ok=(np.abs(np.diff(wall-t))<1.1)&(q[1:]>.07)&(q[:-1]>.07)
    mid=(wall[1:]+wall[:-1])/2
    lags=np.arange(-150,151,2);scores=[]
    for a,b in stops:
        # Compare median visual change during a stop to that immediately before/after it.
        if not any(u+15<a and b<w-15 for _,_,u,w in parts):continue
        valid=ok&(mid>=a-200)&(mid<=b+200)
        if valid.sum()<10:continue
        times=mid[valid][None,:]+lags[:,None];d=delta[valid]
        def mean(mask):return (mask*d).sum(1)/np.maximum(1,mask.sum(1))
        inside=(times>a+4)&(times<b-4)
        outside=((times>a-22)&(times<a-2))|((times>b+2)&(times<b+22))
        stay,move=mean(inside),mean(outside)
        confidence=(move-stay)/(move+stay+.015)
        scores.append(np.where((inside.sum(1)>=3)&(outside.sum(1)>=6),confidence,0))
    report['pause_cues']=len(scores)
    if not scores:return report
    scores=np.array(scores);curve=scores.mean(0);j=int(curve.argmax());lag=int(lags[j]);peak=float(curve[j]);far=float(curve[abs(lags-lag)>25].max())
    agreement=int(np.sum(scores[:,j]>.12))
    report.update(candidate_lag=lag,peak=round(peak,3),runner=round(far,3),agreement=agreement)
    if len(scores)<4 or agreement<max(3,len(scores)*.6) or peak<.18 or peak-far<.1 or abs(lag)>135:return report
    anchors=[[a,b,iso(base+u+lag),iso(base+w+lag)] for a,b,u,w in parts]
    events=list(pair(speeds(tracks),anchors,meta['duration']))
    if events:
        report.update(status='estimated',samples=len(events),utc_minus_camera=lag-zone*3600)
        np.save(out/'paired.npy',np.asarray(events))
    return report


def assess(out,meta,idx,zone):
    if zone is None:return {'status':'video only'}
    try:report=inspect(out,meta,idx,zone)
    except (ValueError,IndexError) as exc:report={'status':'unmatched','reason':str(exc)}
    (out/'gps.json').write_text(json.dumps(report,indent=2))
    return report
