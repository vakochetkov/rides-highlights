"""Shortlist nearby riders and moving vehicle passes from the July 31 visual index."""
import json, subprocess as sp, time, zipfile
import cv2
import numpy as np
from hour_vision import text
from index_ride import ROOT, SOURCE
from traffic_index import detector

OUT=ROOT/'discovery'
CACHE=ROOT/'round3'


def nearby(frame):
    people=bikes=0.
    for cls,q,x,y,w,h in frame:
        if q<.32 or h<34 or y+h/2>320:continue
        if cls==0:people=max(people,q*min(1,h/160))
        if cls==3:bikes=max(bikes,q*min(1,w/175))
    return people,bikes


def preselect(times,v,boxes):
    obj=np.array([nearby(frame) for frame in boxes])
    prompts=['motorcycle riders talking face to face in helmets','another motorcyclist gesturing to the camera',
             'a motorcyclist in a helmet beside the rider at a junction','several motorcycles stopped together',
             'passing a truck on a two-lane country road','motorcycle overtaking a car on a rural road',
             'a large truck or a car fills one side of the rider view']
    sim=v@text(prompts).T
    z=(sim-sim.mean(0))/(sim.std(0)+1e-6)
    social=z[:,:4].mean(1)+1.8*obj[:,0]+1.2*obj[:,1]
    flank=[]
    for frame in boxes:
        flank.append(max([q*min(w/180,1)*min(h/120,1) for c,q,x,y,w,h in frame
                          if c in (2,3,5,7) and abs(x+w/2-320)>105]+[0.]))
    isolated=flank-np.maximum(np.roll(flank,1),np.roll(flank,-1))
    passing=z[:,4:].mean(1)+2.5*isolated+np.asarray(flank)
    return social,passing


def sparse(predict,times):
    path=OUT/'objects.json'
    if path.exists():
        data=json.loads(path.read_text())
        if len(data)!=len(times):raise ValueError('wrong index')
        return data
    boxes=[]
    with zipfile.ZipFile(CACHE/'keyframes.zip') as z:
        for i in range(len(times)):
            bgr=cv2.imdecode(np.frombuffer(z.read(f'{i}.jpg'),np.uint8),cv2.IMREAD_COLOR)
            boxes.append(predict(bgr[:,:,::-1]))
            if i%500==0:print(i,'keyframes',flush=True)
    path.write_text(json.dumps(boxes))
    return boxes


def dense(predict,sec):
    path=OUT/'dense'/f'{sec:.3f}.json'
    if path.exists():return json.loads(path.read_text())
    path.parent.mkdir(exist_ok=True)
    cmd=['ffmpeg','-nostdin','-v','error','-threads','6','-ss',str(sec-6),'-i',str(SOURCE),'-t','12','-an',
         '-vf','fps=4,scale=640:360:flags=fast_bilinear,format=rgb24','-f','rawvideo','pipe:1']
    frames=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(-1,360,640,3)
    if len(frames)!=48:raise ValueError('incomplete window')
    data=[predict(f) for f in frames]
    path.write_text(json.dumps(data));return data


def choose(times,scores,n,gap):
    picks=[]
    for i in np.argsort(-scores):
        if times[i]<12 or times[i]>times[-1]-12:continue
        if all(abs(times[i]-times[j])>gap for j in picks):picks.append(int(i))
        if len(picks)>=n:break
    return picks


def scan():
    start=time.monotonic();cv2.setNumThreads(1);OUT.mkdir(exist_ok=True)
    a=np.load(CACHE/'wide.npz');times=a['pts'];v=a['embeddings']
    predict=detector((0,2,3,5,7));boxes=sparse(predict,times)
    social,passing=preselect(times,v,boxes)
    np.savez(OUT/'encounters.npz',times=times,social=social,passing=passing)
    picks=choose(times,passing,55,25)
    picks+=choose(times,social,20,22)
    # Check a neighborhood around each acceleration, not just the moment with the highest speed.
    for r in json.loads((ROOT/'launches/picks.json').read_text()):
        idx=np.flatnonzero((times>r['start']-28)&(times<r['end']+28))
        for score in [social,passing]:picks.append(int(idx[score[idx].argmax()]))
    for j,i in enumerate(dict.fromkeys(picks)):
        dense(predict,times[i]);print(j+1,round(times[i],1),round(time.monotonic()-start,1),'s',flush=True)

if __name__=='__main__':scan()
