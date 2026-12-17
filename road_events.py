"""Find additional traffic and landmark review windows, not measurements of speed or distance."""
import json, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from tokenizers import Tokenizer
from traffic_index import OUT
from index_ride import ROOT, SOURCE, session, norm

FPS=6

def motion(a,b):
    # Fit image expansion separately from translation (head pans) and roll.
    pts=cv2.goodFeaturesToTrack(a,170,.009,8)
    if pts is None or len(pts)<18:return np.nan
    pos,ok,err=cv2.calcOpticalFlowPyrLK(a,b,pts,None,winSize=(17,17),maxLevel=3)
    sel=(ok[:,0]>0)&(err[:,0]<32)
    if sel.sum()<15:return np.nan
    m,mask=cv2.estimateAffinePartial2D(pts[sel],pos[sel],ransacReprojThreshold=2.6)
    if m is None or mask.sum()<12 or mask.mean()<.32:return np.nan
    return np.hypot(m[0,0],m[0,1])-1

def measure(stamp):
    out=OUT/'flow';out.mkdir(exist_ok=True);cache=out/f'{stamp:.3f}.npy'
    if not cache.exists():
        # Use just the road region; do not track the imprinted time or the cockpit.
        raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-threads','4','-ss',str(stamp-9),'-i',str(SOURCE),'-t','18',
                             '-an','-vf',f'fps={FPS},scale=320:180:flags=fast_bilinear,format=gray,crop=320:96:0:48','-f','rawvideo','pipe:1'])
        frames=np.frombuffer(raw,np.uint8).reshape(-1,96,320)
        seq=np.array([motion(a,b) for a,b in zip(frames,frames[1:])]);np.save(cache,seq)
    return np.load(cache)

def transitions(seq):
    # Compare 2 s either side, ignoring a half-second around the potential change point.
    out=[]
    for i in range(3*FPS,len(seq)-3*FPS,2):
        left=seq[i-15:i-3];right=seq[i+3:i+15]
        if min(np.isfinite(left).sum(),np.isfinite(right).sum())<7:continue
        a,b=np.nanmedian(left),np.nanmedian(right)
        if a<-.004 or b<-.004:continue
        out.append((round(i/FPS-9,3),float(a),float(b),float(np.nanmedian(abs(left)))))
    return out

def detect(job):
    stamp,light,traffic=job; events=[]
    for offset,a,b,idle in transitions(measure(stamp)):
        def put(label,score):events.append((float(score),label,round(stamp+offset,3)))
        if light>=.22 and idle<.0025 and b>.004:
            put('Signal start',light+min(1,b*40)-.04*abs(offset)-100*idle)
        if traffic and .001<a<.02 and b-a>.006:
            put('Acceleration?',min(b-a,.06)+.002*traffic)
        if traffic and a>.008 and b<.015 and a-b>.006:
            put('Braking?',min(a-b,.06)+.002*traffic)
    return events

def features(boxes):
    light=max([q for cls,q,x,y,w,h in boxes if cls==9 and y<215]+[0.])
    cars=[(x+w/2,w,h) for cls,q,x,y,w,h in boxes if cls in (2,3,5,7) and q>.35 and h>=21 and y+h>125 and y<295]
    sides=[max([min(w/240,h/145,1.4) for x,w,h in cars if low<=x<high]+[0.]) for low,high in [(0,238),(402,640)]]
    tight=(max(sides)+1.4*min(sides)+.13*min(len(cars),6)) if len(cars)>=3 else 0.
    return light,tight,len(cars)

def peaks(t,score,n,gap,avoid=()):
    picked=[]
    for i in np.argsort(-score):
        if not np.isfinite(score[i]) or score[i]<=0:break
        if t[i]<15 or t[i]>t[-1]-15:continue
        if any(abs(t[i]-x)<gap for x in avoid) or any(abs(t[i]-t[j])<gap for j in picked):continue
        picked.append(int(i))
        if len(picked)>=n:break
    return picked

def landmark_scores(v):
    queries=['a church with a bell tower and steeple by a road','gold domes of an orthodox cathedral and crosses',
             'a beautiful church in a village landscape','a historic castle or monastery seen from a motorcycle',
             'an interesting monument or historic town square','a scenic viewpoint with a lake or valley']
    tok=Tokenizer.from_file(str(ROOT/'models/tokenizer.json'));tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    ids=np.asarray([x.ids for x in tok.encode_batch(queries)],np.int64)
    text=norm(session('text_model_quantized.onnx').run(None,{'input_ids':ids})[0]);s=v@text.T
    z=(s-s.mean(axis=0))/(s.std(axis=0)+1e-6)
    return z[:,:3].mean(axis=1),z[:,3:].max(axis=1)

def scan():
    cv2.setNumThreads(1)
    index=np.load(OUT/'wide.npz');t=index['pts'];boxes=json.loads((OUT/'boxes.json').read_text())
    light,tight,cars=np.asarray([features(b) for b in boxes]).T
    old=[r['sec'] for r in json.loads((ROOT/'round2/picks.json').read_text())]
    emb=index['embeddings']; change=np.r_[0,1-(emb[:-1]*emb[1:]).sum(axis=1)]
    steady=np.minimum(change,np.roll(change,-1))
    signal=light*(1+np.exp(-steady*24))*(light>=.22)
    jam=tight*(1+.22*np.roll(tight,1)+.22*np.roll(tight,-1))
    starts=peaks(t,signal,28,22,old); traffic=peaks(t,jam,20,28,old)
    variable=abs(np.roll(change,-1)-change)*(cars>=2)*(steady<.06)
    extras=peaks(t,variable,16,30,old+[t[i] for i in starts+traffic])
    # Also inspect less obvious signals when consecutive keyframes look stationary.
    idle=peaks(t,(light>.22)*np.exp(-change*20),18,18,old+[t[i] for i in starts])
    jobs=[(float(t[i]),float(light[i]),float(min(cars[i],5))) for i in dict.fromkeys(starts+traffic+extras+idle)]
    print('Signals:',len(starts),'dense traffic:',len(traffic),'other:',len(extras),flush=True)
    events=[(float(jam[i]),'Close traffic?',float(t[i])) for i in traffic if tight[i]>1.4]
    # A vehicle fills a side of the view briefly; adjacent samples must differ.
    # This is a passing cue, not evidence of who passed whom or how close.
    flank=np.array([max([min(w/200,h/135,1.4) for c,q,x,y,w,h in frame
                         if c in (2,3,5,7) and q>.45 and abs(x+w/2-320)>145]+[0.]) for frame in boxes])
    passing=flank-np.maximum(np.roll(flank,-1),np.roll(flank,1))
    events.extend((float(passing[i]),'Passing?',float(t[i])) for i in peaks(t,passing,15,45,old))
    with ThreadPoolExecutor(2) as pool:
        for k,group in enumerate(pool.map(detect,jobs)):
            events.extend(group)
            if k%10==9:print('Motion windows:',k+1,flush=True)
    (OUT/'events.json').write_text(json.dumps(events))
    return events

if __name__=='__main__':scan()
