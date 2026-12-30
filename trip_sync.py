"""Look for a common signed turn delay per day. No inference across recording gaps."""
from datetime import datetime,timezone
import json, time, sys, subprocess as sp
import numpy as np
import cv2
from trip_source import DAYS,day_info
from align_clock import spans
from bend_sync import bends
from turn_probe import horizontal
from gpx_pair import TRACKS,clean,reliable,speeds,iso,pair


def inputs(day):
    old,folder,meta=day_info(day)
    date=datetime.strptime(day,'%Y%m%d').replace(tzinfo=timezone.utc)
    x=np.load(old/'index.npz');parts=list(spans(x['pts'],x['wall'],x['confidence']))
    files=list(TRACKS.glob(f'{date.date()}*.gpx'))
    if len(files)!=1:return folder,meta,date,parts,[],None
    runs,counts=clean(files[0]);runs=reliable(runs,counts)
    return folder,meta,date,parts,runs,files[0].name


def yaw(source,start,length):
    cmd=['ffmpeg','-v','error','-nostdin','-threads','5','-ss',str(start),'-i',str(source),'-t',str(length),'-an',
         '-vf','fps=6,scale=320:180:flags=fast_bilinear,format=gray,crop=176:64:72:49','-f','rawvideo','pipe:1']
    f=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(-1,64,176)
    if abs(len(f)-6*length)>3:raise ValueError('Incomplete yaw probe')
    return np.asarray([horizontal(a,b) for a,b in zip(f,f[1:])])


def consensus(matrix,lags):
    # Split by event, not by frame. Odd and even groups must agree without choosing the other's lag.
    if len(matrix)<8:return dict(status='insufficient',events=len(matrix))
    n=np.isfinite(matrix).sum(0);good=n>=max(7,.65*len(matrix))
    def curve(m):
        k=np.isfinite(m).sum(0)
        return np.divide(np.nansum(m,axis=0),np.maximum(k,1))
    def peak(m):return int(np.argmax(np.where(good,curve(m),-np.inf)))
    idx=peak(matrix);lag=int(lags[idx]);score=curve(matrix)
    test=[int(lags[peak(matrix[p::2])]) for p in [0,1]]
    away=good&(abs(lags-lag)>12)
    runner=float(score[away].max()) if away.any() else 9.
    agree=int((matrix[:,idx]>0).sum());used=int(n[idx]);strength=float(score[idx])
    ok=(good[idx] and abs(lag)<max(lags)-3 and max(abs(t-lag) for t in test)<=5 and
        agree>=.75*used and strength>.38 and strength>runner+.15)
    return dict(status='estimated' if ok else 'unmatched',events=len(matrix),delay=lag,folds=test,
                used=used,agree=agree,peak=round(strength,3),runner=round(runner,3))


def run(day):
    folder,meta,date,parts,runs,name=inputs(day);cv2.setNumThreads(1)
    probes=folder/'sync';probes.mkdir(exist_ok=True)
    rows=bends(runs,date.timestamp(),parts,-10800);matrix=[];lags=np.arange(-90,91)
    for center,turn in rows:
        a,b,_,_=next(p for p in parts if p[0]<=center<=p[1]);lo=max(int(np.ceil(a)),center-96);hi=min(int(b),center+96)
        path=probes/f'yaw-{lo}-{hi}.npy'
        if not path.exists():np.save(path,yaw(meta['path'],lo,hi-lo))
        y=np.load(path);values=[]
        for delay in lags:
            start=6*(center+delay-lo-4);v=y[start:start+48]
            if start<0 or len(v)<46 or np.isfinite(v).sum()<21:values.append(np.nan);continue
            values.append(np.nanmean(np.clip(v,-8,8))*np.sign(turn))
        matrix.append(values)
        if len(matrix)%5==0:print(day,len(matrix),len(rows),consensus(np.array(matrix),lags),flush=True)
    report=consensus(np.array(matrix),lags) if name else dict(status='no matching GPX',events=0)
    if report['status']=='estimated':
        delta=-10800-report['delay'];base=date.timestamp()+delta
        anchors=[[a,b,iso(base+u),iso(base+v)] for a,b,u,v in parts]
        paired=np.asarray(list(pair(speeds(runs),anchors,meta['duration'])))
        if len(paired):
            np.save(folder/'paired.npy',paired)
            report.update(source=folder.name,track=name,estimated_spans=anchors,utc_minus_camera=delta,samples=len(paired))
        else:report['status']='unmatched'
    tmp=folder/'clock.tmp';tmp.write_text(json.dumps(report,indent=2));tmp.replace(folder/'clock.json')
    print(day,'result',{k:v for k,v in report.items() if k not in ('estimated_spans','track')},flush=True)

if __name__=='__main__':
    for day in sys.argv[1:] or DAYS:run(day)
