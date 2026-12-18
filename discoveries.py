"""Find extra moments before/after the old picks, not just the original peak."""
import json
import numpy as np
from encounters import OUT,CACHE,ROOT,SOURCE,nearby,text
from review_reels import render
from union_review import archive,export,merge
from gpx_pair import utc


def passing_track(frames):
    # Look for a vehicle ahead growing toward the right edge and exiting. Slow enough
    # to suppress typical oncoming flashes. This does not establish passing direction.
    tracks=[]
    for i,frame in enumerate(frames):
        for cls,q,x,y,w,h in sorted(frame,key=lambda b:-b[1]):
            cx=x+w/2;cy=y+h/2
            if cls not in (2,3,5,7) or q<.38 or w<30 or h<26 or cx<210 or cy>307:continue
            matches=[]
            for j,tr in enumerate(tracks):
                last,c,u,v,size=tr[-1]
                if not 1<=i-last<=2 or (cls!=c and {cls,c}!={5,7}):continue
                cost=abs(u-cx)/max(w,65)+abs(v-cy)/max(h,45)+abs(np.log(size/w))
                if cost<1.1:matches.append((cost,j))
            if matches:tr=tracks[min(matches)[1]]
            else:tr=[];tracks.append(tr)
            tr.append((i,cls,cx,cy,w))
    best=(0.,0,0)
    for tr in tracks:
        if len(tr)<6:continue
        idx,cls,x,y,w=np.asarray(tr).T
        peak=int(np.argmax(w));edge=x+w/2
        if peak<3 or edge.max()<603 or x[-1]<480 or w[peak]<100:continue
        growth=w[peak]/max(25,np.mean(w[:2]));travel=x[-1]-np.mean(x[:2])
        if growth<1.45 or travel<72 or idx[-1]>=46:continue
        score=min(growth,4)+min(travel/100,2.4)+min(len(tr)/12,1.5)+min(w[peak]/240,1.3)
        best=max(best,(float(score),int(idx[peak]),len(tr)))
    return best


def candidates():
    index=np.load(OUT/'encounters.npz');times=index['times']
    visual=np.load(CACHE/'wide.npz')['embeddings']
    queries=['winding paved road curving through beautiful woodland','dramatic mountain road bend with panoramic scenery',
             'a country road curving through fields under an open sky','an intersection with parked cars in town',
             'a closeup of the motorcycle dashboard blocking the road']
    sim=visual@text(queries).T;z=(sim-sim.mean(0))/(sim.std(0)+1e-6)
    scenic=z[:,:3].max(1)-.36*z[:,3:].max(1)
    bends=[];passes=[];people=[]
    for turn in json.loads((OUT/'All bends.json').read_text())['events']:
        sec=turn['sec'];idx=np.flatnonzero(abs(times-sec)<7)
        if turn['speed']<24 or not len(idx):continue
        score=float(np.mean(scenic[idx]))+.45*float(scenic[idx].max())+min(turn['score']/80,1.1)+min(turn['speed']/100,.9)
        bends.append((score,sec,turn['label']+' · GPX + scenery'))
    for p in sorted((OUT/'dense').glob('*.json')):
        sec=float(p.stem);frames=json.loads(p.read_text());j=int(abs(times-sec).argmin())
        score,i,n=passing_track(frames)
        if score:passes.append((score,sec-6+(i+.5)/4,f'Passing? · expanding vehicle, {n} frames'))
        evidence=np.asarray([nearby(f) for f in frames]);both=(evidence[:,0]>.15)&(evidence[:,1]>.18)
        if both.sum()<6:continue
        score=float(index['social'][j])+min(both.sum()/12,2.)+np.mean(evidence[:,0])
        people.append((score,sec,f'Rider interaction? · person + bike in {both.sum()}/48 frames'))
    return {'Bends':bends,'Passes':passes,'Riders':people}


def select(pools,previous):
    rows=[]
    launches=[x for x in previous if x['group']=='Pulls']
    clocks=json.loads(next((ROOT/'telemetry').glob('*/estimated-clock.json')).read_text())['estimated_spans']
    old=merge(previous)
    def proximity(t):
        delay=min((max(0,r['start']-t,t-r['end']) for r in launches),default=1000)
        return (2.0 if delay<20 else 1.4) if delay<=60 else 0.
    for group,events in pools.items():
        seen=[]
        for score,t,label in sorted(events,key=lambda x:-(x[0]+proximity(x[1]))):
            if any(abs(t-s)<(105 if group=='Bends' else 40) for s in seen):continue
            before,after={'Bends':(8,8),'Passes':(9,7),'Riders':(12,12)}[group]
            a,b=t-before,t+after
            # Avoid cutting across the big wall-clock jumps; allow the short timestamp glitches.
            for left,right in zip(clocks,clocks[1:]):
                if utc(right[2])-utc(left[3])<30:continue
                if left[1]<t<right[0]:a=b;break
                if a<right[0]<=t:a=right[0]
                if t<=left[1]<b:b=left[1]
            if b-a<10 or a<0 or b>17030:continue
            if any(a<x['end'] and b>x['start'] for x in rows):continue
            # Permit overlap only when there are at least eight new seconds of context.
            overlap=sum(max(0,min(b,x['end'])-max(a,x['start'])) for x in old)
            if b-a-overlap<8:continue
            if proximity(t):label+=' · near a pull'
            rows.append(dict(group=group,label=label,start=round(a,3),end=round(b,3),score=float(score)))
            seen.append(t)
            if len(seen)>=8:break
        print(group,len(events),'qualified;',len(seen),'added',flush=True)
    return sorted(rows,key=lambda x:x['start'])


def main():
    prev=archive()+json.loads((OUT/'hour.json').read_text(encoding='utf8'))['shots']
    rows=select(candidates(),prev)
    (OUT/'extras.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    export(OUT/'Discoveries.csv',rows)
    render(SOURCE,OUT,'Discoveries',rows)

if __name__=='__main__':main()
