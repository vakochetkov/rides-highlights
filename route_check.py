"""Compare public landmark proximity to available clock spans locally. No map or network."""
from datetime import datetime, timedelta, timezone
import math, sys
from xml.etree import ElementTree as ET
from gpx_pair import TRACKS
from story_review import read,folder

LOCAL=timezone(timedelta(hours=3))


def near(track,day,lat,lon,radius):
    """Short-range tangent plane. No interpolation over missing fixes."""
    hits=[];last=None
    for p in ET.parse(track).iterfind('.//{*}trkpt'):
        raw=p.findtext('{*}time')
        if not raw:continue
        t=datetime.fromisoformat(raw.replace('Z','+00:00'))
        if t.tzinfo is None or t.astimezone(LOCAL).strftime('%Y%m%d')!=day:continue
        dist=111195*math.hypot(float(p.get('lat'))-lat,(float(p.get('lon'))-lon)*math.cos(math.radians(lat)))
        if dist>radius:continue
        if last is None or not 0<(t-last).total_seconds()<=4:hits.append([])
        hits[-1].append((t,dist));last=t
    return hits


def report(day,lat,lon,radius=720):
    meta=read(folder(day)/'clock.json')
    if meta.get('status')!='estimated':raise ValueError('No synchronized track')
    spans=[(datetime.fromisoformat(u),datetime.fromisoformat(v)) for _,_,u,v in meta['estimated_spans']]
    for hit in near(TRACKS/meta['track'],day,lat,lon,radius):
        center,d=min(hit,key=lambda p:p[1]);a=hit[0][0];b=hit[-1][0]
        covered=sum(any(lo<=t<=hi for lo,hi in spans) for t,_ in hit)
        print(day,*[t.astimezone(LOCAL).strftime('%H:%M:%S') for t in (a,center,b)],
              'nearest',round(d),'m;',covered,'of',len(hit),'fixes inside estimated camera spans')

if __name__=='__main__':report(sys.argv[1],*map(float,sys.argv[2:]))
