"""Find camera/GPX offset from signed turns in eight independent video slices."""
from datetime import datetime,timezone
import numpy as np
from align_clock import OUT, SOURCE, TRACKS, clean, reliable, spans


def turn_rates(tracks,day):
    out=np.full(86400,np.nan)
    for r in tracks:
        ts,lat,lon=np.asarray(r).T
        x,y=np.diff(lon)*np.cos(np.radians(lat.mean())),np.diff(lat)
        headings=np.unwrap(np.arctan2(x,y));mid=(ts[1:]+ts[:-1])/2-day
        v=np.hypot(x,y)*111195/np.diff(ts)
        delta=np.degrees(np.diff(headings))/np.diff(mid)
        for j,turn in enumerate(delta):
            if min(v[j],v[j+1])<4 or abs(turn)>36:continue
            out[round((mid[j]+mid[j+1])/2)]=turn
    return out


def offsets(gyro,road,first,parts):
    t=np.arange(len(gyro))/6+first
    clock=np.full(len(t),np.nan)
    for a,b,u,v in parts:
        ok=(t>=a)&(t<=b);clock[ok]=u+(t[ok]-a)*(v-u)/(b-a)
    w=[];x=[]
    for i in range(0,len(t)-24,6):
        z=gyro[i:i+24];c=clock[i:i+24]
        if np.isfinite(c).all() and np.isfinite(z).sum()>=18:
            w.append(round(np.mean(c)));x.append(np.nanmean(np.clip(z,-7,7)))
    if len(w)<100:raise ValueError('Insufficient video motion data')
    lag=np.arange(-1200,1201)
    idx=np.array(w)[None,:]-10800+lag[:,None]
    # At least two valid observations per 3 seconds. No estimation across long GPX gaps.
    valid=np.isfinite(road);num=np.convolve(valid.astype(float),np.ones(3),'same');sm=np.convolve(np.nan_to_num(road),np.ones(3),'same')/np.maximum(1,num)
    ok=(num[idx]>=2)&valid[idx];y=np.clip(sm[idx],-8,8);x=np.array(x)[None,:]
    n=ok.sum(axis=1);den=np.maximum(n[:,None],1)
    y=ok*(y-(y*ok).sum(axis=1,keepdims=True)/den);x=ok*(x-(x*ok).sum(axis=1,keepdims=True)/den)
    r=(x*y).sum(axis=1)/np.maximum(1e-9,np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1));r[n<100]=np.nan
    return lag,r,n


def main():
    date=datetime.strptime(SOURCE.name[:8],'%Y%m%d').replace(tzinfo=timezone.utc)
    track,stats=clean(next(TRACKS.glob(f'{date.date()}*.gpx')));road=turn_rates(reliable(track,stats),date.timestamp())
    c=np.load(OUT/'clock.npz');parts=list(spans(c['pts'],c['wall'],c['confidence']))
    all_r=[]
    for f in sorted(OUT.glob('yaw-*.npy')):
        start=int(f.stem.split('-')[1]);lag,r,n=offsets(np.load(f),road,start,parts)
        if not np.isfinite(r).any():continue
        i=np.nanargmax(r);all_r.append((start,r,n))
        print(start,'best offset from UTC+3:',lag[i],'r',round(float(r[i]),3),'n',n[i],'best >15s away',round(float(np.nanmax(r[abs(lag-lag[i])>15])),3))
    if all_r:
        scores=np.array([np.nan_to_num(r) for _,r,n in all_r]).mean(axis=0);j=np.argmax(scores)
        print('Mean correlation peak:',lag[j], 'r',round(float(scores[j]),3),'runner up outside 15s',round(float(scores[abs(lag-lag[j])>15].max()),3))
        print('At common peak:',[(k,round(float(r[j]),2),int(n[j])) for k,r,n in all_r])

if __name__=='__main__':main()
