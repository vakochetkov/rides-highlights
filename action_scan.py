"""Fresh, higher-rate traffic searches away from the existing diary selections."""
from pathlib import Path
import sys, json, subprocess as sp
import numpy as np
import cv2
from trip_source import ROOT,blocks
from hour_vision import text
from traffic_index import detector
from recovery_motion import folder
from story_review import spans_for,read

OUT=ROOT/'action'
FPS=5


def diary(day):
    raw=(ROOT/'story/Review.html').read_text(encoding='utf8').split('const data=',1)[1]
    return next(x for x in json.JSONDecoder().raw_decode(raw)[0]['days'] if x['day']==day)


def windows(day):
    src=folder(day);meta=read(src/'source.json');spans=spans_for(meta)
    tiles=list(blocks(meta['duration']));width=17
    vectors=[];e=[];y=[]
    for tile in tiles:
        name=Path(tile['file']).with_suffix('.npz')
        i=tile['lo']-tile['start'];n=round(tile['hi'])-tile['lo']
        with np.load(src/name) as z:vectors.append(z['vectors'][i:i+n])
        with np.load(ROOT/'recovery'/day/name) as z:
            for k,arr in [('exp',e),('yaw',y)]:
                a=np.nan_to_num(z[k]);arr.append(np.median(np.resize(a,n*6).reshape(n,6),axis=1))
    exp=np.concatenate(e);yaw=np.concatenate(y);v=np.vstack(vectors)
    prompts=['passing a large semi truck close on the right of the rider','a close side view of a truck trailer cab and wheels',
             'a car very close to the right edge of the frame on a busy highway','a motorcycle overtaking a car on an open country road',
             'lane splitting through traffic jams between two cars','motorcyclist squeezing between rows of trucks',
             'following a car in front on a two lane highway','motorcycle helmet camera fast riding in traffic',
             'riding a motorcycle on a clear empty road','standing next to a parked motorcycle at a gas station',
             'looking down at a motorcycle fuel tank and a phone']
    sim=v@text(prompts).T
    z=(sim-sim.mean(0))/(sim.std(0)+1e-7)
    def smooth(a,n):return np.convolve(a,np.ones(n)/n,'same')
    traffic=z[:,:8].max(1)-.38*z[:,8]-.45*z[:,9:].max(1)
    flow=np.clip(exp,0,.1)*10
    motion=smooth(flow,5)+.2*smooth(np.clip(abs(yaw),0,6),3)
    rise=np.roll(smooth(flow,5),-3)-np.roll(smooth(flow,5),3)
    valid=np.zeros(len(v),bool)
    for a,b in spans:valid[int(np.ceil(a))+width//2:int(b)-width//2]=True
    for r in diary(day)['rows']:
        if r['tier']==0:valid[max(0,int(r['a'])-5):int(r['b'])+5]=False
    old=[x for f in src.glob('road-*.detail.json') for x in read(f)['events'] if x['method']=='pass']
    chosen=[]
    def add(t):
        t=int(round(t))
        if not valid[t]:return False
        chosen.append(t);valid[max(0,t-13):t+14]=False;return True
    for x in sorted(old,key=lambda x:-x['score']):add(x['sec'])
    for count,s in [(44,traffic+.3*motion),(36,z[:,:2].mean(1)-.5*z[:,9]+motion),
                    (30,z[:,4:6].mean(1)+.5*motion),(26,traffic*.4+rise*3+smooth(flow,4))]:
        for i in np.argsort(-s):
            if add(i):count-=1
            if not count:break
    for t in sorted(chosen):
        tile=next(x for x in tiles if x['lo']<=t<x['hi'])
        yield t,src/tile['file'],t-8-tile['start']


def run(day):
    cv2.setNumThreads(1);out=OUT/day/'tracks';out.mkdir(exist_ok=True,parents=True)
    jobs=list(windows(day));print(len(jobs),'windows',flush=True);predict=detector((2,3,5,7))
    for j,(t,path,start) in enumerate(jobs,1):
        f=out/f'{t:05}.json'
        if f.exists():continue
        cmd=['ffmpeg','-v','error','-nostdin','-threads','3','-ss',str(start),'-i',str(path),'-t','17','-an',
             '-filter_threads','1','-vf',f'fps={FPS},scale=640:360:flags=fast_bilinear,format=rgb24','-f','rawvideo','pipe:1']
        frames=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(17*FPS,360,640,3)
        boxes=[predict(frame) for frame in frames];tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(boxes));tmp.replace(f)
        if j%10==0 or j==len(jobs):print(j,t,flush=True)

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else '20260617')
