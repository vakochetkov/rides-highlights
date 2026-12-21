"""Per-recording visual cache for Novatek days. No GPS offset or old picks inherited."""
import json, re, subprocess as sp, time
from pathlib import Path
import cv2
import numpy as np
from index_ride import ROOT, session, norm
from clock_sync import match
from traffic_index import detector

OUTPUT=ROOT/'rides'
VERSION=1


def media(source):
    source=Path(source).resolve(strict=True)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'format=duration:stream=width,height','-of','json',str(source)]))
    w,h=(info['streams'][0][k] for k in ('width','height'))
    meta=dict(path=str(source),bytes=source.stat().st_size,mtime=source.stat().st_mtime_ns,
              width=w,height=h,duration=float(info['format']['duration']),version=VERSION)
    out=OUTPUT/source.name
    out.mkdir(exist_ok=True,parents=True)
    manifest=out/'source.json'
    if manifest.exists() and json.loads(manifest.read_text(encoding='utf8'))!=meta:
        raise ValueError(f'Cache belongs to another input: {out}. Move that output aside first.')
    manifest.write_text(json.dumps(meta,indent=2),encoding='utf8')
    return out,meta


def scan(out,meta,nets):
    if (out/'index.npz').exists() and (out/'objects.json').exists():return
    start=time.perf_counter();cv2.setNumThreads(1)
    if not nets:
        nets['clip']=session('vision_model_fp16.onnx',True)
        nets['detect']=detector((0,2,3,5,7))
    clock=(meta['width'],meta['height'])==(1920,1080) and (ROOT/'runtime/train.gray').is_file()
    graph='scale=640:360:flags=fast_bilinear'
    if clock:
        graph='split=2[w][c];[w]'+graph+'[road];[c]crop=208:48:1686:1010,pad=640:48:0:0[stamp];[road][stamp]vstack'
    cmd=['ffmpeg','-nostdin','-hide_banner','-nostats','-skip_frame','nokey','-i',meta['path'],'-an',
         '-vf',graph+',format=rgb24,showinfo=checksum=0','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    mean=np.array([.48145466,.4578275,.40821073],np.float32);std=np.array([.26862954,.26130258,.27577711],np.float32)
    vectors=[];boxes=[];stamps=[];quality=[];height=408 if clock else 360
    log=out/'decode.log'
    with log.open('wb') as stderr,sp.Popen(cmd,stdout=sp.PIPE,stderr=stderr) as proc:
        while raw:=proc.stdout.read(16*640*height*3):
            frames=np.frombuffer(raw,np.uint8).reshape(-1,height,640,3)
            small=[]
            for f in frames:
                image=f[:360];boxes.append(nets['detect'](image))
                if clock:stamps.append(cv2.cvtColor(f[360:,:208],cv2.COLOR_RGB2GRAY))
                thumb=cv2.resize(image,(224,224),interpolation=cv2.INTER_AREA);small.append(thumb)
                gray=cv2.cvtColor(thumb,cv2.COLOR_RGB2GRAY)
                quality.append((gray.mean(),cv2.Laplacian(gray,cv2.CV_32F).var()))
            pixels=((np.asarray(small,np.float32)/255-mean)/std).transpose(0,3,1,2).copy()
            vectors.extend(norm(nets['clip'].run(None,{'pixel_values':pixels})[0]))
            if len(vectors)%512==0:print(out.name,len(vectors),round(time.perf_counter()-start,1),'s',flush=True)
        if proc.wait():raise RuntimeError(f'See {log}')
    pts=np.array([float(t) for t in re.findall(r'\bpts_time:([\d.eE+-]+)',log.read_text(errors='replace'))])
    if not (len(pts)==len(vectors)>2 and np.all(np.diff(pts)>0) and 0<=meta['duration']-pts[-1]<20):
        raise ValueError(f'Unexpected timestamps/frame count: {log}')
    wall=np.full(len(pts),-1);confidence=np.zeros(len(pts))
    if clock:
        train=np.fromfile(ROOT/'runtime/train.gray',np.uint8).reshape(32,48,208)
        wall,confidence=match(train,np.asarray(stamps))
    (out/'objects.json').write_text(json.dumps(boxes))
    np.savez(out/'index.tmp.npz',pts=pts,vectors=np.asarray(vectors),quality=np.asarray(quality),
             wall=wall,confidence=confidence,seconds=time.perf_counter()-start)
    (out/'index.tmp.npz').replace(out/'index.npz')
    print('Indexed',out.name,len(pts),round(time.perf_counter()-start,1),'s',flush=True)

if __name__=='__main__':
    import sys
    nets={}
    for file in sys.argv[1:]:scan(*media(file),nets)
