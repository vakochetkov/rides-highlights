"""Second look: inspect the actual approach and exit, not just a salient still."""
import json, time, sys, subprocess as sp
import cv2
import numpy as np
from trip_source import DAYS,day_info,blocks
from encounters import preselect,nearby
from traffic_index import detector
from discoveries import passing_track
from road_events import features,landmark_scores
from hour_vision import text


def dense(path,start,predict):
    cmd=['ffmpeg','-v','error','-nostdin','-threads','3','-ss',str(start),'-i',str(path),'-t','12','-an',
         '-vf','fps=4,scale=640:360:flags=fast_bilinear,format=rgb24','-f','rawvideo','pipe:1']
    f=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(-1,360,640,3)
    if len(f)!=48:raise ValueError('Short encounter')
    return [predict(frame) for frame in f]


def separated(t,s,n,gap,seen=()):
    keep=[]
    for j in np.argsort(-s):
        if not np.isfinite(s[j]):break
        if all(abs(t[j]-a)>=gap for a in [*seen,*keep]):keep.append(float(t[j]))
        if len(keep)>=n:break
    return keep


def detail(tile,path,t,social,passing,traffic,predict):
    origin=tile['start'];data=np.load(path.with_suffix('.npz'));v=data['vectors']
    tv=origin+np.arange(len(v))+.5
    valid=(t>=max(origin+8,tile['lo']))&(t<min(tile['hi'],tile['end']-8))
    sparse=t[valid];chosen=[]
    for values,n in [(passing,5),(social,3),(traffic,2)]:
        chosen+=separated(sparse,values[valid],n,14,chosen)
    # Additionally sample events which were BETWEEN the old 4-second I frames.
    q=v@text(['a motorcycle passing a car on the right edge of the frame','a rider wearing a helmet next to another motorcycle',
        'a close truck seen from the side','a long straight empty road','a scenic winding highway through the trees',
        'a beautiful river or lake beside the road','an open road through green hills under a dramatic sky','a forest gravel or dirt road']).T
    z=(q-q.mean(0))/(q.std(0)+1e-6);m=(tv>=max(origin+8,tile['lo']))&(tv<min(tile['hi'],tile['end']-8))
    for j in range(3):chosen+=separated(tv[m],(z[:,j]-.4*z[:,3])[m],1,12,chosen)
    events=[]
    def put(method,sec,score,detail):events.append(dict(method=method,sec=float(sec),score=float(score),detail=detail))
    for sec in sorted(chosen):
        frames=dense(path,sec-origin-6,predict)
        score,where,n=passing_track(frames)
        if score:put('pass',sec-6+(where+.5)/4,score,f'Vehicle grows and exits to the right · {n} tracked frames')
        obj=np.array([nearby(f) for f in frames]);both=(obj[:,0]>.15)&(obj[:,1]>.18)
        if both.sum()>=6:
            center=sec-6+(np.median(np.flatnonzero(both))+.5)/4
            put('rider',center,min(3,both.sum()/10)+np.mean(obj)+social[abs(t-sec).argmin()]*.25,f'Person and motorcycle together in {both.sum()} of 48 frames')
        tight=np.array([features(f)[1] for f in frames]);hits=(tight>1.55).sum()
        if hits>=5:put('traffic',sec-6+(tight.argmax()+.5)/4,tight.max()+min(1,hits/18),f'Large vehicles beside the camera in {hits} of 48 frames')
    church,poi=landmark_scores(v)
    checks=[]
    for typ,score in [('church',church),('landmark',poi),('scenery',z[:,4:7].max(1)-.35*z[:,3]),('gravel',z[:,7])]:
        s=np.convolve(score,[.18,.64,.18],mode='same')
        for sec in separated(tv[m],s[m],2 if typ in ('church','scenery') else 1,24,[x['sec'] for x in checks]):
            val=s[abs(tv-sec).argmin()]
            if val>1.6:checks.append(dict(type=typ,sec=sec,score=float(val)))
    return dict(windows=len(chosen),events=events,checks=checks)


def run(days):
    cv2.setNumThreads(1);predict=detector((0,2,3,5,7))
    for day in days:
        old,folder,meta=day_info(day);idx=np.load(old/'index.npz');t=idx['pts']
        boxes=json.loads((old/'objects.json').read_text());social,passing=preselect(t,idx['vectors'],boxes)
        traffic=np.array([features(b)[1] for b in boxes])
        for tile in blocks(meta['duration']):
            path=folder/tile['file'];dest=path.with_suffix('.detail.json')
            if dest.exists():continue
            limit=time.monotonic()+1500
            while not path.with_suffix('.json').exists():
                if time.monotonic()>limit:raise TimeoutError(path)
                time.sleep(3)
            start=time.monotonic();data=detail(tile,path,t,social,passing,traffic,predict)
            tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(data,allow_nan=False));tmp.replace(dest)
            print(day,path.name,data['windows'],len(data['events']),len(data['checks']),round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':run(sys.argv[1:] or DAYS)
