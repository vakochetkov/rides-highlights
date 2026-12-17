"""Independent offset evidence from low-motion intervals and short, low-displacement GPS gaps.
Gaps are only used as timing cues. Never fill a missing fix or write a speed of zero.
"""
from datetime import datetime, timezone
import numpy as np
from align_clock import OUT,SOURCE,TRACKS,clean,reliable,spans,iso
from gpx_pair import distance


def stops(tracks,day):
    for r,q in zip(tracks,tracks[1:]):
        a,b=r[-1],q[0];duration=b[0]-a[0]
        if 15<=duration<=180 and distance(a,b)<min(110,1.5*duration):
            yield a[0]-day,b[0]-day


def quiet(parts):
    for f in sorted(OUT.glob('sync-*.npy')):
        start=int(f.stem.split('-')[1]);v=np.load(f)
        still=np.nanmedian(np.abs(v[:len(v)//8*8].reshape(-1,8)),axis=1)<.0018
        for i,j in np.where(np.diff(np.r_[0,still,0]))[0].reshape(-1,2):
            if i==0 or j==len(still) or j-i<3:continue
            a,b=start+4*i,start+4*j
            for lo,hi,u,w in parts:
                if lo<=a<b<=hi:
                    yield a,b,u+(a-lo)*(w-u)/(hi-lo)-10800,u+(b-lo)*(w-u)/(hi-lo)-10800


def main():
    date=datetime.strptime(SOURCE.name[:8],'%Y%m%d').replace(tzinfo=timezone.utc)
    tracks,stats=clean(next(TRACKS.glob(f'{date.date()}*.gpx')));gaps=list(stops(reliable(tracks,stats),date.timestamp()))
    c=np.load(OUT/'clock.npz');parts=list(spans(c['pts'],c['wall'],c['confidence']))
    observations=list(quiet(parts));lags=np.arange(-1200,1201);score=np.zeros(len(lags))
    for a,b,u,v in observations:
        # Overlap of stationary and GPS-pause windows. Cap contribution of any one long stop.
        score+=np.max([np.maximum(0,np.minimum(v+lags,q)-np.maximum(u+lags,p))/(max(v-u,q-p)) for p,q in gaps],axis=0)
    best=lags[score.argmax()];print('Peak relative to UTC+3',best,round(float(score.max()),2),'runner-up >20s away',round(float(score[abs(lags-best)>20].max()),2),'out of',len(observations))
    for a,b,u,v in observations:
        p,q=min(gaps,key=lambda pq:abs(pq[1]-v-best));print(a,b,'nearest GPS pause end',iso(q)[11:19],'implied delta',round(q-v),'s', 'start',round(p-u),'s')

if __name__=='__main__':main()
