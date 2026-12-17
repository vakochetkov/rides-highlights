"""July 31 Novatek burned-in HH:MM:SS. Local template OCR, no cloud, no TS needed."""
from pathlib import Path
import json, subprocess as sp
import cv2
import numpy as np
from index_ride import ROOT, SOURCE

OUT=ROOT/'telemetry'/SOURCE.stem
CROP='crop=208:48:1686:1010,format=gray'

def extract():
    train=ROOT/'runtime/train.gray';clock=ROOT/'runtime/clock.gray'
    if not train.exists():
        sp.run(['ffmpeg','-v','error','-n','-nostdin','-hwaccel','d3d11va','-hwaccel_output_format','d3d11','-i',str(SOURCE),'-t','32','-an','-vf','fps=1,hwdownload,format=nv12,'+CROP,'-f','rawvideo',str(train)],check=True)
    if not clock.exists():
        sp.run(['ffmpeg','-v','error','-n','-nostdin','-skip_frame','nokey','-i',str(SOURCE),'-an','-vf',CROP,'-fps_mode','passthrough','-f','rawvideo',str(clock)],check=True)
    return train,clock

def match(train,frames):
    # Last digit in 1 Hz training samples was visually checked: 8 9 0 1 2 3 4 5 6 7.
    def edges(block):
        # Use edges instead of luminance: bright sky and dark asphalt behind the digits.
        x=block.reshape(-1,26).astype(np.float32)
        xy=np.hstack([cv2.Sobel(x,cv2.CV_32F,1,0),cv2.Sobel(x,cv2.CV_32F,0,1)])
        return xy.reshape(-1,48,52)[:,3:44].reshape(len(block),-1)
    def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)
    glyphs=edges(train[:,:,182:]);templates=unit(np.stack([glyphs[(d+2)%10::10].mean(axis=0) for d in range(10)]))
    digits=[];margins=[]
    for col in (0,1,3,4,6,7):
        score=unit(edges(frames[:,:,26*col:26*(col+1)]))@templates.T
        digits.append(score.argmax(axis=1));margins.append(np.diff(np.sort(score,axis=1)[:,-2:],axis=1).ravel())
    hh,mm,ss=np.array(digits)[::2]*10+np.array(digits)[1::2]
    return np.where((hh<24)&(mm<60)&(ss<60),hh*3600+mm*60+ss,-1),np.min(margins,axis=0)

def read_clock():
    train,clock=extract();t=np.load(ROOT/'trial/index.npz')['pts']
    images=np.fromfile(clock,np.uint8).reshape(-1,48,208)
    if len(images)!=len(t):raise ValueError('Clock crop count does not match input frames')
    ts,confidence=match(np.fromfile(train,np.uint8).reshape(32,48,208),images)
    OUT.mkdir(exist_ok=True,parents=True)
    np.savez(OUT/'clock.npz',pts=t,wall=ts,confidence=confidence)
    return t,ts,confidence

if __name__=='__main__':
    t,s,c=read_clock();print('Clock samples',len(t),'consistent increments',sum(abs(np.diff(s-t))<1.1))
