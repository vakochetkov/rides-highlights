"""Scan the full width of the July 31 recording locally, using the existing keyframe PTS."""
import hashlib, json, subprocess as sp, time, zipfile
import cv2
import numpy as np
from index_ride import ROOT, SOURCE, session, norm

OUT=ROOT/'round3'
YOLO_SHA='c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'

def detector(classes=(2,3,5,7,9)):
    if hashlib.sha256((ROOT/'models/yolox.onnx').read_bytes()).hexdigest()!=YOLO_SHA:
        raise ValueError('Expected OpenCV Zoo YOLOX November 2022 FP32 weights')
    net=session('yolox.onnx',True)
    grid=[]
    for step in (8,16,32):
        grid.extend((x,y,step) for y in range(640//step) for x in range(640//step))
    grid=np.asarray(grid,np.float32)
    canvas=np.full((1,3,640,640),114,np.float32)
    def predict(rgb):
        canvas[0,:,:360,:]=rgb.transpose(2,0,1)
        pred=net.run(None,{'images':canvas})[0][0]
        ix=np.where(pred[:,4]>.15)[0]; p=pred[ix];g=grid[ix]
        ids=np.argmax(p[:,5:],axis=1);scores=p[:,4]*np.max(p[:,5:],axis=1)
        mask=np.isin(ids,classes) & (scores>.15)
        if not mask.any():return []
        p,g,ids,scores=p[mask],g[mask],ids[mask],scores[mask]
        wh=np.exp(p[:,2:4])*g[:,2:3]; xy=(p[:,:2]+g[:,:2])*g[:,2:3]-wh/2
        boxes=np.column_stack([xy,wh]).round().astype(int).tolist()
        keep=cv2.dnn.NMSBoxesBatched(boxes,scores.tolist(),ids.tolist(),.15,.5)
        return [[int(ids[j]),round(float(scores[j]),3),*boxes[j]] for j in keep if 0<boxes[j][1]+boxes[j][3]/2<360]
    return predict

def main():
    cv2.setNumThreads(1);start=time.monotonic();OUT.mkdir(exist_ok=True)
    a=np.load(ROOT/'trial/index.npz');t=a['pts'];assert str(a['source'])==str(SOURCE) and SOURCE.stat().st_size==int(a['size'])
    predict=detector(); model=session('vision_model_fp16.onnx',True)
    mean=np.array([.48145466,.4578275,.40821073],np.float32);std=np.array([.26862954,.26130258,.27577711],np.float32)
    cmd=['ffmpeg','-v','error','-nostdin','-skip_frame','nokey','-i',str(SOURCE),'-an','-vf','scale=640:360:flags=fast_bilinear,format=rgb24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    boxes=[];emb=[];batch=[]
    with zipfile.ZipFile(OUT/'keyframes.zip','w') as z,sp.Popen(cmd,stdout=sp.PIPE) as p:
        while b:=p.stdout.read(640*360*3):
            frame=np.frombuffer(b,np.uint8).reshape(360,640,3)
            boxes.append(predict(frame));batch.append(cv2.resize(frame,(224,224),interpolation=cv2.INTER_AREA))
            z.writestr(f'{len(boxes)-1}.jpg',cv2.imencode('.jpg',frame[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,86])[1].tobytes())
            if len(batch)==16 or len(boxes)==len(t):
                x=((np.asarray(batch,np.float32)/255-mean)/std).transpose(0,3,1,2).copy()
                emb.extend(norm(model.run(None,{'pixel_values':x})[0]));batch=[]
            if len(boxes)%256==0: print(len(boxes),'frames',sum(map(len,boxes)),'boxes',round(time.monotonic()-start,1),'s',flush=True)
        assert p.wait()==0 and len(t)==len(boxes)==len(emb)
    np.savez(OUT/'wide.npz',pts=t,embeddings=np.asarray(emb));(OUT/'boxes.json').write_text(json.dumps(boxes))
    print('Complete:',len(boxes),'frames',round(time.monotonic()-start,1),'s')

if __name__=='__main__': main()
