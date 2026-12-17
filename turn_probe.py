"""Test alignment using direction changes, independently from estimated speed or GPS gaps."""
import cv2, numpy as np, subprocess as sp
from clock_sync import OUT,SOURCE


def horizontal(a,b):
    # Near the horizon, sideways motion is dominated by yaw. Reject side edges.
    f=cv2.goodFeaturesToTrack(a,150,.01,6)
    if f is None or len(f)<15:return np.nan
    q,ok,err=cv2.calcOpticalFlowPyrLK(a,b,f,None,winSize=(17,17),maxLevel=3)
    valid=(ok[:,0]>0)&(err[:,0]<32)
    if valid.sum()<12:return np.nan
    m,mask=cv2.estimateAffinePartial2D(f[valid],q[valid],ransacReprojThreshold=2.4)
    if m is None or mask.sum()<10:return np.nan
    return a.shape[1]/2-m[0]@np.array([a.shape[1]/2,a.shape[0]/2,1])


def segment(start,length):
    cmd=['ffmpeg','-v','error','-nostdin','-hwaccel','d3d11va','-hwaccel_output_format','d3d11','-ss',str(start),'-t',str(length),'-i',str(SOURCE),'-an',
         '-vf',r'select=not(mod(n\,5)),hwdownload,format=nv12,scale=320:180:flags=fast_bilinear,format=gray,crop=176:64:72:49',
         '-fps_mode','passthrough','-f','rawvideo','pipe:1']
    buf=sp.check_output(cmd);f=np.frombuffer(buf,np.uint8).reshape(-1,64,176)
    if abs(len(f)-6*length)>6:raise ValueError('unexpected frame count')
    return [horizontal(a,b) for a,b in zip(f,f[1:])]

if __name__=='__main__':
    cv2.setNumThreads(1)
    for start in [12000,8050,5000,14320,3800,15300,9500,16200]:
        file=OUT/f'yaw-{start}.npy'
        if file.exists():continue
        v=segment(start,360);np.save(file,v);print(start,len(v),np.isfinite(v).sum(),flush=True)
