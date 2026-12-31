"""Measure sections of road within one cleaned GPX run and one continuous recording."""
import xml.etree.ElementTree as ET
import numpy as np
from gpx_pair import TRACKS, utc
from specialists import blocks


def elevations(track):
    result={}
    for p in ET.parse(track).iterfind('.//{*}trkpt'):
        t=p.findtext('{*}time');z=p.findtext('{*}ele')
        if not t or not z:continue
        try:h=float(z);ts=utc(t)
        except ValueError:continue
        if -450<h<6000:result[ts]=h
    return result


def route_geometry(b):
    """Compare bearings at equal distances, not arbitrary phone update intervals."""
    t,_,lat,lon,v=b.T
    x=np.radians(lon-lon[0])*6371000*np.cos(np.radians(lat.mean()));y=np.radians(lat-lat[0])*6371000
    s=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    if s[-1]<250:return []
    grid=np.arange(0,s[-1],25.);gx,gy,gt=[np.interp(grid,s,a) for a in (x,y,t)]
    heading=np.unwrap(np.arctan2(gx[2:]-gx[:-2],gy[2:]-gy[:-2]))
    delta=np.degrees(np.diff(heading));delta[abs(delta)<1.8]=0
    rows=[]
    for width in (10,18,30):
        for i in range(0,len(delta)-width+1,2):
            a=gt[i];z=gt[i+width+2];m=(t>=a)&(t<=z)
            if not 11<=z-a<=45 or m.sum()<7 or v[m].min()<6 or np.median(v[m])<10:continue
            angles=delta[i:i+width];left=-np.minimum(angles,0).sum();right=np.maximum(angles,0).sum()
            sweep=max(left,right);reverse=min(left,right);arc=left+right
            if arc<28 or max(abs(angles))>.62*arc:continue
            kind='winding' if reverse>=12 else 'sweep'
            score=min(arc,145)+min(35,reverse)*1.6+min(28,np.median(v[m]))-.65*max(abs(angles))
            rows.append((kind,a,z,score,f'{round(arc)}° cumulative direction change over {25*(width+2)} m'))
    return rows


def pace(b):
    """Sustained lower-speed launches and rolling increases. No gap can stand in for a start."""
    t=b[:,0];v=b[:,4]*3.6;rows=[]
    for j in range(len(t)-5):
        if v[j]>np.min(v[max(0,j-3):j+3])+2:continue
        for k in range(j+4,len(t)-1):
            dt=t[k]-t[j]
            if dt>19:break
            if dt<5:continue
            low=max(v[j],v[j+1]);high=min(v[k],v[k+1]);gain=high-low
            if gain<(32 if low<45 else 25) or gain/dt<1.9:continue
            if np.maximum(0,-np.diff(v[j:k+1])).sum()>7:continue
            score=gain+2*gain/dt+min(12,(50-low)/3) if low<50 else gain+3*gain/dt
            rows.append(('pull' if low<45 else 'roll',t[j],t[k+1],score,
                         f'Estimated {round(low)} → {round(high)} km/h within one GPS run'))
    return rows


def relief(b,alt):
    t=b[:,0];z=np.array([alt.get(x,np.nan) for x in b[:,1]]);rows=[]
    if len(z)<15:return rows
    for i in range(0,len(t)-14,3):
        j=np.searchsorted(t,t[i]+30);x=z[i:j];ts=t[i:j]
        if len(x)<15 or np.ptp(ts)<20 or not np.isfinite(x).all() or b[i:j,4].min()<9:continue
        if np.max(abs(np.diff(x)/np.diff(ts)))>4:continue
        sm=np.array([np.median(q) for q in np.array_split(x,5)])
        height=sm[-1]-sm[0];mag=abs(height)
        if mag<11 or np.sum(abs(np.diff(sm)))>1.35*mag:continue
        rows.append(('relief',ts[0],ts[-1],mag,('Climbing' if height>0 else 'Descending')+' profile · smoothed elevation, not a grade measurement'))
    return rows


def search(clock,duration):
    if clock.get('status')!='estimated':return []
    alt=elevations(TRACKS/clock['track']);hits=[]
    for b in blocks(0,duration,clock):
        if np.any(np.diff(b[:,0])>3.1) or np.any(np.diff(b[:,0])<=0):continue
        for kind,a,z,score,note in route_geometry(b)+pace(b)+relief(b,alt):
            hits.append(dict(method=kind,a=max(0,a-5),b=min(duration,z+4),score=float(score),note=note))
    return hits
