"""Track vehicles from ahead to either side; leave passing direction for visual review."""
from collections import Counter
from math import log
import json,sys
import numpy as np
from action_scan import OUT,FPS,diary,read


def link(frames):
    tracks=[]
    for i,frame in enumerate(frames):
        for k,q,x,y,w,h in sorted(frame,key=lambda box:-box[1]):
            if k not in (2,3,5,7) or q<.33 or w<24 or h<19 or y+h/2>300:continue
            u=x+w/2;v=y+h/2
            options=[]
            for j,tr in enumerate(tracks):
                t,cls,cx,cy,width,height=tr[-1]
                if not 1<=i-t<=2 or (cls!=k and {cls,k}!={5,7}):continue
                cost=abs(cx-u)/max(60,w,width)+abs(cy-v)/max(42,h,height)+abs(log(w/width))+.4*abs(log(h/height))
                if cost<1.05:options.append((cost,j))
            if options:tr=tracks[min(options)[1]]
            else:tr=[];tracks.append(tr)
            tr.append((i,k,u,v,w,h))
    return tracks


def outward(tr):
    if len(tr)<7:return
    t,k,x,y,w,h=np.array(tr).T
    # A vehicle already beside the rider is not an observed approach.
    side='right' if x[-1]>320 else 'left'
    if side=='left':x=640-x
    edge=x+w/2
    if edge.max()<608 or x[-1]<445 or np.median(x[:3])>475:return
    peak=int(np.argmax(w));growth=w[peak]/max(25,np.median(w[:3]));travel=x[-1]-np.median(x[:3])
    if peak<3 or growth<1.45 or travel<72 or w[peak]<98 or t[-1]>=17*FPS-2:return
    score=min(4,growth)+min(2.5,travel/100)+min(1.5,len(tr)/13)+min(1.35,w[peak]/225)
    return dict(side=side,start=int(t[0]),end=int(t[-1]),peak=int(t[peak]),kind=int(k[peak]),score=round(float(score),3))


def assess(frames,center):
    events=[e for tr in link(frames) if (e:=outward(tr))]
    both=[]
    for i,frame in enumerate(frames):
        sides={int(x+w/2>320) for k,q,x,y,w,h in frame if k in (2,5,7) and q>.45 and w>85 and h>63 and (x<110 or x+w>530)}
        if len(sides)==2:both.append(i)
    right=[e for e in events if e['side']=='right']
    # Both-side traffic can be filtering; a lone left-side track may just be oncoming.
    peak=max(right or events,key=lambda e:e['score'],default=None)
    if not peak and len(both)<7:return
    i=peak['peak'] if peak else np.median(both)
    return dict(center=center,t=round(float(center-8+(i+.5)/FPS),2),both=len(both),events=events,
                score=round((peak['score'] if peak else 0)+min(4,max(0,len(right)-1))*1.3+min(3,len(both)/9),2))


def analyze(day):
    src=OUT/day;prior=[r for r in diary(day)['rows'] if r['tier']==0]
    hits=[]
    for f in sorted((src/'tracks').glob('*.json')):
        r=assess(read(f),int(f.stem))
        if r and all(r['t']<x['a']-2 or r['t']>x['b']+2 for x in prior):hits.append(r)
    (src/'leads.json').write_text(json.dumps(hits,allow_nan=False),encoding='utf8')
    print(len(hits),Counter(len(r['events']) for r in hits))
    for r in hits:print(r['center'],r['t'],r['score'],r['both'],''.join(e['side'][0]+str(e['kind']) for e in r['events']))

if __name__=='__main__':analyze(sys.argv[1] if len(sys.argv)>1 else '20260617')
