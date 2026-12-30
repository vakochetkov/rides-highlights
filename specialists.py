"""Local specialist trials. No GPX coordinates leave the process or enter the outputs."""
import configparser, json, sys, time
from datetime import datetime,timezone
import numpy as np
from gpx_pair import TRACKS,clean,reliable,speeds,utc,distance
from hour_trial import ROOT, VIDEO, START, LENGTH, prepare
from launches import TELEMETRY

OUT=ROOT/'discovery'
STORY=ROOT/'runtime/ride-storyteller'
POV=ROOT/'runtime/gopro-algo'


def blocks(lo,hi,clock=None):
    # A block is the intersection of one reliable GPS run and one camera span.
    if clock is None:
        meta=json.loads((TELEMETRY/'estimated-clock.json').read_text())
        if meta['source']!=TELEMETRY.name+'.mp4':raise ValueError('wrong GPX metadata')
    else:
        if clock.get('status')!='estimated':return
        meta=clock
    tracks,counts=clean(TRACKS/meta['track']);tracks=reliable(tracks,counts)
    by_time={(k,t):s for k,t,s in speeds(tracks)}
    for a,b,u,v in meta['estimated_spans']:
        u,v=utc(u),utc(v)
        if b<lo or a>=hi:continue
        for k,track in enumerate(tracks):
            if track[-1][0]<u or track[0][0]>v:continue
            rows=[]
            for ts,lat,lon in track[1:]:
                if not u<=ts<=v:continue
                t=a+(b-a)*(ts-u)/(v-u)
                if lo<=t<hi:rows.append((t,ts,lat,lon,by_time[k,ts]/3.6))
            if len(rows)>=4:yield np.asarray(rows)


def turns(lo,hi,minimum,clock=None):
    sys.path.insert(0,str(STORY))
    from app.gps.turns import RoutePoint, sharp_turns
    rows=[]
    for block in blocks(lo,hi,clock):
        points=[];dist=0.
        for i,(t,ts,lat,lon,speed) in enumerate(block):
            if i:dist+=distance(block[i-1,1:4],block[i,1:4])
            points.append(RoutePoint(datetime.fromtimestamp(ts,timezone.utc),lat,lon,None,dist,speed))
        for turn in sharp_turns(tuple(points),min_degrees=minimum):
            center=float(np.interp(turn.middle.timestamp(),block[:,1],block[:,0]))
            a,b=turn.start_time.timestamp(),turn.end_time.timestamp()
            speed=float(np.median(block[(block[:,1]>=a)&(block[:,1]<=b),4])*3.6)
            rows.append(dict(sec=center,score=abs(turn.degrees),speed=speed,label='Right bend?' if turn.is_right else 'Left bend?'))
    return rows


def pov(lo=START,hi=START+LENGTH,video=VIDEO,clock=None):
    sys.path.insert(0,str(POV))
    from pov import config,signals,segments
    from pov.telemetry import Telemetry,Series
    cfg=config.load(POV/'config.toml')
    # Ignore the camera's very quiet audio with near-constant DC bias; use speed only.
    raws=[];starts=[]
    for block in blocks(lo,hi,clock):
        t=block[:,0]-lo;duration=t[-1]-t[0]
        if duration<12:continue
        # gps_fix=2 is the upstream gate for a usable speed series, not a measured fix quality.
        tel=Telemetry(video,duration,speed=Series(t-t[0],block[:,4]),gps_fix=2)
        raws.append(signals.analyse_file(tel,cfg))
        starts.append(float(t[0]+lo))
    if not raws:return []
    stats=signals.RideStats.collect(raws,cfg)
    curves=[signals.finalise(raw,cfg,stats) for raw in raws]
    threshold=segments.ride_threshold(curves,cfg)
    rows=[]
    for start,curve in zip(starts,curves):
        for s in segments.build(video,curve,cfg,threshold):
            rows.append(dict(sec=start+s.peak_time,score=s.score,native_start=start+s.start,
                             native_end=start+s.end,label='Sustained speed?' ))
    return rows


def prompt_baseline(vectors=None,origin=START):
    # Reference experiment, NOT the upstream CUDA scan or full editor. Use their default
    # config and scan formula with the existing local, source-matched B/32 embeddings.
    from hour_vision import text
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read(ROOT/'runtime/ai-autoedit/config.ini',encoding='utf8')
    pos,neg=([s.strip() for s in cfg['clip_prompts'][key].splitlines() if s.strip()] for key in ['positive','negative'])
    weight=cfg.getfloat('clip_scoring','neg_weight')
    v=(np.load(ROOT/'hour/fresh-clip.npy') if vectors is None else vectors)[::3]
    sim=v@text(pos+neg).T
    score=sim[:,:len(pos)].mean(1)-weight*sim[:,len(pos):].mean(1)
    smooth=np.convolve(score,np.ones(3)/3,mode='same')
    smooth[0],smooth[-1]=score[:2].mean(),score[-2:].mean()
    maxima=np.flatnonzero((smooth[1:-1]>=0)&(smooth[1:-1]>=smooth[:-2])&(smooth[1:-1]>=smooth[2:]))+1
    peaks=[]
    for i in maxima:
        if not peaks or i-peaks[-1]>=10:peaks.append(i)
        elif smooth[i]>smooth[peaks[-1]]:peaks[-1]=i
    return [dict(sec=float(origin+3*i+.5),score=float(smooth[i]),label='Touring prompts') for i in peaks]


def distinct(rows,n=8,gap=24):
    keep=[]
    for r in sorted(rows,key=lambda r:-r['score']):
        if r['sec']<START+6 or r['sec']>START+LENGTH-6:continue
        if all(abs(r['sec']-x['sec'])>=gap for x in keep):keep.append(r)
        if len(keep)==n:break
    return sorted(keep,key=lambda r:r['sec'])


def main():
    OUT.mkdir(exist_ok=True)
    digest=prepare()
    if json.loads((ROOT/'hour/RideHighlights.json').read_text())['input']!=digest:raise ValueError('Wrong hour')
    for name,func in [('Storyteller',lambda:turns(START,START+LENGTH,25)),('POV',pov),('Touring prompts',prompt_baseline),('All bends',lambda:turns(0,17030,30))]:
        start=time.perf_counter();rows=func();picks=distinct(rows) if name!='All bends' else rows
        elapsed=round(time.perf_counter()-start,3)
        print(name,len(rows),'events',len(picks),'picks',elapsed,'s',flush=True)
        (OUT/(name+'.json')).write_text(json.dumps(dict(seconds=elapsed,events=rows,picks=picks),indent=2))

if __name__=='__main__':main()
