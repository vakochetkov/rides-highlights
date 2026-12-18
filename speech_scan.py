"""Local Silero voice-activity trace, not transcription or speaker identification."""
import hashlib, subprocess as sp, time
import numpy as np
import onnxruntime as ort
from index_ride import ROOT, SOURCE

OUT = ROOT / 'discovery'
SHA = 'f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31'


def scan(source, dest, filtered=False):
    start = time.perf_counter()
    model = ROOT/'models/silero_vad.onnx'
    if hashlib.sha256(model.read_bytes()).hexdigest()!=SHA:
        raise ValueError('Unexpected Silero model')
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    net = ort.InferenceSession(str(model), sess_options=options, providers=['CPUExecutionProvider'])
    state = np.zeros((2,1,128),np.float32)
    sr = np.array(16000,np.int64)
    buf = np.zeros((1,576),np.float32)
    probs=[]
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(source),'-vn','-ac','1','-ar','16000','-f','f32le','pipe:1']
    if filtered:
        cmd[-1:-1]=['-af','highpass=f=150,lowpass=f=4300,volume=44dB,alimiter=limit=0.9:latency=1']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        while chunk:=proc.stdout.read(512*4*256):
            for block in np.frombuffer(chunk[:len(chunk)//2048*2048],'<f4').reshape(-1,512):
                buf[0,64:]=block
                p,state=net.run(None,{'input':buf,'state':state,'sr':sr})
                probs.append(p.item()); buf[0,:64]=block[-64:]
            if len(probs)%32768==0:print('seconds',round(len(probs)*.032),flush=True)
        if proc.wait():raise ValueError('audio decode failed')
    elapsed=time.perf_counter()-start
    dest.parent.mkdir(exist_ok=True,parents=True)
    np.savez(dest,prob=np.asarray(probs,np.float32),seconds=elapsed,source=source.name,size=source.stat().st_size)
    print(source.name,len(probs),round(elapsed,2),'s, speech-like seconds',round(np.sum(np.array(probs)>.5)*.032),flush=True)

if __name__=='__main__':
    scan(ROOT/'hour/input/ride.mp4',OUT/'hour-speech.npz')
    scan(SOURCE,OUT/'day-speech.npz')
    scan(SOURCE,OUT/'day-filtered.npz',filtered=True)
