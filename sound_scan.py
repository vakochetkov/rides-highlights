"""Inspect quiet camera audio on the original timeline; no automatic speech or RPM labels."""
import json,sys,subprocess as sp
from pathlib import Path
import numpy as np
from recovery_motion import folder,ROOT

OUT=ROOT/'action'
SR=16000
N=SR//4
HZ=np.fft.rfftfreq(N,1/SR)
WIN=np.hanning(N).astype('f')
BANDS=((20,56),(72,130),(130,350),(350,850),(850,1850),(2100,3900),(4100,7000))


def db(x):return 20*np.log10(np.maximum(1e-9,x))


def measure(samples):
    """Quarter-second Hann-windowed RMS, excluding persistent 62.5 Hz and 2 kHz lines."""
    dc=samples.mean(1,keepdims=True);centered=samples-dc
    power=np.abs(np.fft.rfft(centered*WIN))**2*(2/(N*np.sum(WIN**2)))
    levels=[db(np.sqrt(power[:,(HZ>=lo)&(HZ<hi)].sum(1))) for lo,hi in BANDS]
    metrics=np.column_stack([dc,db(centered.std(1)),db(np.max(abs(centered),axis=1)),*levels])
    # Keep a compact spectrum for checking rising harmonics, not the underlying audio.
    return metrics,np.round(db(np.sqrt(power[:,18:250]))).clip(-145,0).astype(np.int16)


def scan(day):
    meta=json.loads((folder(day)/'source.json').read_text(encoding='utf8'));source=Path(meta['path']);info=source.stat()
    if info.st_size!=meta['bytes'] or info.st_mtime_ns!=meta['mtime']:raise ValueError('Source changed')
    dest=OUT/day/'audio.npz';dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():return
    cmd=['ffmpeg','-nostdin','-v','error','-i',str(source),'-map','0:a:0','-vn','-af',f'aresample={SR}:async=1:first_pts=0',
         '-ac','1','-f','f32le','pipe:1']
    metrics=[];spectra=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        while chunk:=p.stdout.read(N*4*256):
            frames=np.frombuffer(chunk,'<f4');frames=frames[:len(frames)//N*N].reshape(-1,N)
            if not len(frames):break
            a,b=measure(frames);metrics.append(a);spectra.append(b)
            if len(metrics)%32==0:print(day,len(metrics)*64,flush=True)
        if p.wait()!=0:raise ValueError('Decode failed')
    x=np.vstack(metrics);spec=np.vstack(spectra)
    if abs(len(x)/4-meta['duration'])>.5:raise ValueError((day,len(x)/4,meta['duration']))
    tmp=dest.with_suffix('.tmp.npz');np.savez_compressed(tmp,x=x,spec=spec,hz=HZ[18:250],source=source.name);tmp.replace(dest)
    print(day,len(x)/4,'seconds',np.round(np.percentile(x[:,1:],[1,50,99,100],axis=0),1),flush=True)

if __name__=='__main__':
    for day in sys.argv[1:]:scan(day)
