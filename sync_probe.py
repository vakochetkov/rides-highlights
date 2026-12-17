"""Obtain an independent motion signal to check a camera to GPS offset. No video exports."""
import cv2, numpy as np, subprocess as sp
from clock_sync import OUT, SOURCE
from road_events import motion


def segment(start,length):
    # Paired images 2 frames apart, twice a second. Use expansion, not apparent object size.
    cmd=['ffmpeg','-v','error','-nostdin','-hwaccel','d3d11va','-hwaccel_output_format','d3d11','-ss',str(start),'-t',str(length),'-i',str(SOURCE),'-an',
         '-vf',r'select=eq(mod(n\,15)\,0)+eq(mod(n\,15)\,2),hwdownload,format=nv12,scale=320:180:flags=fast_bilinear,format=gray,crop=320:96:0:48',
         '-fps_mode','passthrough','-f','rawvideo','pipe:1']
    buf=sp.check_output(cmd);f=np.frombuffer(buf,np.uint8).reshape(-1,96,320)
    if abs(len(f)-4*length)>6:raise ValueError('unexpected frame count')
    return [motion(a,b) for a,b in zip(f[::2],f[1::2])]

if __name__=='__main__':
    cv2.setNumThreads(1)
    for start in [3800,5000,8050,9500,12000,14320,15300,16200]:
        file=OUT/f'sync-{start}.npy'
        if file.exists():continue
        v=segment(start,360);np.save(file,v);print(start,len(v),np.isfinite(v).sum(),flush=True)
