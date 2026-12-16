"""Local only. Cache one CLIP embedding per HEVC keyframe, using its actual PTS."""
from pathlib import Path
import re, sys, subprocess as sp, time, json
import numpy as np
import onnxruntime as ort
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/'novatek/Movie/20260731_140519_210825.h265.mp4'

def session(name, gpu=False):
    opts=ort.SessionOptions(); opts.enable_mem_pattern=False; opts.intra_op_num_threads=4; opts.log_severity_level=3
    return ort.InferenceSession(str(ROOT/'models'/name),opts,providers=['DmlExecutionProvider','CPUExecutionProvider'] if gpu else ['CPUExecutionProvider'])

def norm(x):
    if not np.isfinite(x).all(): raise ValueError('Non-finite CLIP output')
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)

def build():
    start=time.perf_counter(); model=session('vision_model_fp16.onnx',True)
    print(model.get_providers(),flush=True)
    out=ROOT/'trial'; stderr=out/'decode.log'; batch=16; frame_bytes=224*224*3
    mean=np.array([.48145466,.4578275,.40821073],np.float32); std=np.array([.26862954,.26130258,.27577711],np.float32)
    cmd=['ffmpeg','-nostdin','-hide_banner','-nostats','-skip_frame','nokey','-i',str(SOURCE),'-an','-vf','scale=398:224:flags=fast_bilinear,crop=224:224,format=rgb24,showinfo=checksum=0','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    data=[]
    with stderr.open('wb') as log, sp.Popen(cmd,stdout=sp.PIPE,stderr=log) as p:
        while buf:=p.stdout.read(frame_bytes*batch):
            a=np.frombuffer(buf,dtype=np.uint8).reshape(-1,224,224,3); n=len(a)
            if n<batch: a=np.pad(a,((0,batch-n),(0,0),(0,0),(0,0)),mode='edge')
            x=((a.astype(np.float32)/255.-mean)/std).transpose(0,3,1,2).copy()
            data.extend(norm(model.run(None,{'pixel_values':x})[0][:n]))
            if len(data)%512==0: print(len(data),round(time.perf_counter()-start,1),flush=True)
        if p.wait(): raise RuntimeError('see decode.log')
    pts=np.array([float(t) for t in re.findall(r'\bpts_time:([\d.eE+-]+)',stderr.read_text(errors='replace'))]); assert len(data)==len(pts)>0 and np.all(np.diff(pts)>0),(len(data),len(pts))
    np.savez(out/'index.npz',pts=pts,embeddings=np.array(data),source=str(SOURCE),size=SOURCE.stat().st_size)
    print('Indexed',len(data),'frames',pts[0],pts[-1],'seconds. Runtime:',round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__': build()
