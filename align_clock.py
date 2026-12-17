"""Compare cleaned GPS motion to independent optical motion; never bridge missing camera time."""
import csv, json, argparse
from datetime import datetime,timezone
import numpy as np
from clock_sync import ROOT,OUT,SOURCE
from gpx_pair import TRACKS,clean,reliable,speeds,iso,pair


def spans(t,wall,margin):
    # Bad OCR, backward steps, missing samples and discontinuities all split spans.
    valid=(margin>.07)&(wall>=0)
    cuts=np.flatnonzero((abs(np.diff(wall-t))>1.1)|(~valid[1:])|(~valid[:-1])|(np.diff(t)>5))+1
    for group in np.split(np.arange(len(t)),cuts):
        if len(group)<3:continue
        a,b=group[0],group[-1]
        if abs((wall[b]-wall[a])-(t[b]-t[a]))>1.1:continue
        yield float(t[a]),float(t[b]),int(wall[a]),int(wall[b])


def series(parts,day,events):
    # No extrapolation; only compare motion samples with a dense GPS reading at that second.
    gps=np.full(86400,np.nan)
    for _,ts,v in events:
        k=round(ts-day)
        if 0<=k<len(gps):gps[k]=v
    for f in sorted(OUT.glob('sync-*.npy')):
        first=int(f.stem.split('-')[1]); expansion=np.load(f)
        t=np.arange(len(expansion))*.5+first
        w=np.full(len(t),np.nan)
        for a,b,u,v in parts:
            m=(t>=a)&(t<=b)
            w[m]=u+(t[m]-a)*(v-u)/(b-a)
        # Median of short groups suppresses helmet movements. Each video block
        # gets one vote regardless of how many points the GPX provides.
        ws=[];ys=[]
        for i in range(0,len(t)-7,4):
            times=w[i:i+8]; vals=expansion[i:i+8]
            if np.isfinite(times).all() and np.ptp(times)<5 and np.isfinite(vals).sum()>=5:
                ws.append(round(np.mean(times)));ys.append(np.clip(np.nanmedian(vals),0,.045))
        if len(ws)<40:continue
        offsets=np.arange(-1200,1201)
        idx=np.asarray(ws)[None,:]-10800+offsets[:,None]
        speeds_at=gps[idx];x=np.asarray(ys)[None,:];ok=np.isfinite(speeds_at)
        count=ok.sum(axis=1);den=np.maximum(1,count[:,None]);y=np.nan_to_num(speeds_at)
        y=ok*(y-y.sum(axis=1,keepdims=True)/den);x=ok*(x-(x*ok).sum(axis=1,keepdims=True)/den)
        corr=(x*y).sum(axis=1)/np.maximum(1e-9,np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1))
        corr[count<max(55,len(ws)*.5)]=np.nan
        yield first,offsets,corr,count


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--utc-minus-camera',type=int,help='Estimated signed seconds including timezone and device lag. Writes provisional files only.')
    args=parser.parse_args();date=datetime.strptime(SOURCE.name[:8],'%Y%m%d').replace(tzinfo=timezone.utc);day=date.timestamp()
    files=list(TRACKS.glob(f'{date.date()}*.gpx'))
    if len(files)!=1:raise ValueError('Require one matching track')
    track=files[0]; tracks,stats=clean(track);tracks=reliable(tracks,stats);events=list(speeds(tracks))
    c=np.load(OUT/'clock.npz');parts=list(spans(c['pts'],c['wall'],c['confidence']))
    with (OUT/'camera-clock.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['start_s','end_s','camera_start','camera_end']);writer.writerows((a,b,iso(day+u)[11:19],iso(day+v)[11:19]) for a,b,u,v in parts)
    print('Camera spans',len(parts),'supported seconds',round(sum(b-a for a,b,u,v in parts)),dict(stats))
    for start,offsets,corr,count in series(parts,day,events):
        if not np.isfinite(corr).any():print(start,'low coverage');continue
        i=np.nanargmax(corr);print(start,'best relative to UTC+3:',offsets[i],'s / r',round(float(corr[i]),3),'n',count[i], 'at zero:',round(float(corr[1200]),3))
    if args.utc_minus_camera is None:return
    anchors=[[a,b,iso(day+u+args.utc_minus_camera),iso(day+v+args.utc_minus_camera)] for a,b,u,v in parts]
    matches=list(pair(events,anchors,float(c['pts'][-1])))
    if not matches:raise ValueError('Zero overlap')
    (OUT/'estimated-clock.json').write_text(json.dumps(dict(source=SOURCE.name,track=track.name,utc_minus_camera=args.utc_minus_camera,verified=False,estimated_spans=anchors),indent=2))
    with (OUT/'estimated-pairs.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['estimated_video_seconds','run','median_kmh']);writer.writerows(matches)
    times=np.array([a for a,k,v in matches]);runs=np.array([k for a,k,v in matches])
    cuts=(np.diff(runs)!=0)|(np.diff(times)>3.1)|(np.diff(times)<=0)
    duration=np.diff(times)[~cuts].sum()
    print(len(matches),'estimated pairs;',round(float(duration),1),'seconds between consecutive supported samples')
    library=ROOT/'library/ranges.json'
    if library.exists():
        rows=json.loads(library.read_text(encoding='utf8'));counts=[]
        with (OUT/'estimated-coverage.csv').open('w',newline='',encoding='utf8') as f:
            writer=csv.writer(f);writer.writerow(['start_s','end_s','labels','estimated_GPS_samples','supported_s'])
            for r in rows:
                a,b=r['start'],r['end'];n=int(np.sum((times>=a)&(times<=b)))
                coverage=np.maximum(0,np.minimum(b,times[1:])-np.maximum(a,times[:-1]))[~cuts].sum()
                counts.append(coverage);writer.writerow([a,b,' / '.join(r['labels']),n,round(float(coverage),2)])
        print('Library coverage:',sum(x>0 for x in counts),'ranges with some support;',round(float(sum(counts)),1),'s total')

if __name__=='__main__':main()
