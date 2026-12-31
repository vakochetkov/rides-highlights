"""Measure signed camera turns and optical expansion, independently of GPS and CLIP labels."""
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
import sys, json
import cv2
import numpy as np
from trip_source import ROOT,blocks
from turn_probe import horizontal
from road_events import motion

OUT=ROOT/'recovery'


def folder(day):return ROOT/('approach' if day<'20260619' else 'trip')/day


def probe(job):
    day,path,tile=job
    dest=OUT/day/(path.stem+'.npz')
    if dest.exists():return
    cmd=['ffmpeg','-v','error','-nostdin','-threads','2','-ss',str(tile['lo']-tile['start']),'-i',str(path),
         '-t',str(tile['hi']-tile['lo']),'-an','-filter_threads','1','-vf','fps=6,scale=320:180:flags=fast_bilinear,format=gray,crop=320:96:0:48','-f','rawvideo','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        prev=None;rows=[]
        while buf:=proc.stdout.read(320*96*60):
            for frame in np.frombuffer(buf,np.uint8).reshape(-1,96,320):
                if prev is None:rows.append((0.,0.))
                else:rows.append((horizontal(prev[1:65,72:248],frame[1:65,72:248]),motion(prev,frame)))
                prev=frame
        if proc.wait() or abs(len(rows)-(tile['hi']-tile['lo'])*6)>3:raise ValueError(path)
    yaw,exp=np.array(rows).T;tmp=dest.with_suffix('.tmp.npz');np.savez(tmp,yaw=yaw,exp=exp);tmp.replace(dest)
    print(day,path.name,len(rows),flush=True)


def run(days):
    cv2.setNumThreads(1);jobs=[]
    for day in days:
        src=folder(day);(OUT/day).mkdir(exist_ok=True,parents=True)
        meta=json.loads((src/'source.json').read_text(encoding='utf8'))
        jobs.extend((day,src/t['file'],t) for t in blocks(meta['duration']))
    with ThreadPoolExecutor(4) as pool:list(pool.map(probe,jobs))

if __name__=='__main__':run(sys.argv[1:] or ['20260617','20260618'])
