"""Optional telemetry layer for the acceleration proxies. No geocoder, tile requests or absolute coordinates."""
import json, math
from gpx_pair import TRACKS, clean, reliable, speeds, utc
from launches import ROOT, OUT, TELEMETRY


def trace(row, tracks, events, spans):
    run=row['run']
    # One continuous GPS run AND one camera span. Never draw across an uncertain pause.
    a,b,u,v=next((a,b,utc(u),utc(v)) for a,b,u,v in spans if a<=row['low']<=row['high']<=b)
    by_time={t:s for k,t,s in events if k==run}
    data=[]
    for t,lat,lon in tracks[run]:
        if not u<=t<=v or t not in by_time:continue
        second=a+(t-u)*(b-a)/(v-u)-row['start']
        if 0<=second<=row['end']-row['start']:
            if not data:lat0,lon0=lat,lon
            east=(lon-lon0)*111195*math.cos(math.radians(lat0));north=(lat-lat0)*111195
            data.append([round(second,3),round(east),round(north),round(by_time[t])])
    if len(data)<5 or any(q[0]-p[0]>3.1 for p,q in zip(data,data[1:])):raise ValueError('Unreliable trace')
    return data


def build():
    meta=json.loads((TELEMETRY/'estimated-clock.json').read_text())
    tracks,stats=clean(TRACKS/meta['track']);tracks=reliable(tracks,stats);events=list(speeds(tracks))
    rows=json.loads((OUT/'picks.json').read_text())
    for i,r in enumerate(rows):
        r['trace']=trace(r,tracks,events,meta['estimated_spans'])
        r['file']=f'Rolling pulls parts/{i:02d}.mp4'
    template=(ROOT/'launch.template.html').read_text(encoding='utf8')
    (OUT/'Review.html').write_text(template.replace('/*ROWS*/',json.dumps(rows)),encoding='utf8')

if __name__=='__main__':build()
