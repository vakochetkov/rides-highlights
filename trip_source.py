"""Continuous, overlapping references from the original source. Never rewrite the fast pass."""
from pathlib import Path
import json, os, subprocess as sp, time, sys

ROOT=Path(__file__).resolve().parent
# Keep the original trip and its browser vote namespace intact.
APPROACH=os.environ.get('RIDE_TRIP')=='approach'
OUT=ROOT/('approach' if APPROACH else 'trip')
DAYS=('20260617','20260618') if APPROACH else ('20260619','20260620','20260621')


def day_info(day):
    if day not in DAYS:raise ValueError(day)
    (old,)=list((ROOT/'rides').glob(day+'_*.mp4'))
    meta=json.loads((old/'source.json').read_text(encoding='utf8'))
    p=Path(meta['path']);stat=p.stat()
    if (p.name,stat.st_size,stat.st_mtime_ns)!=(old.name,meta['bytes'],meta['mtime']):raise ValueError('Source changed')
    folder=OUT/day;folder.mkdir(parents=True,exist_ok=True)
    manifest=folder/'source.json'
    if manifest.exists() and json.loads(manifest.read_text(encoding='utf8'))!=meta:raise ValueError('Different trip cache')
    if not manifest.exists():manifest.write_text(json.dumps(meta),encoding='utf8')
    return old,folder,meta


def blocks(duration):
    # Guard bands allow comparing cuts across scoring tile boundaries on one player.
    cuts=[0]+list(range(600,int(duration)-179,600))+[duration]
    for lo,hi in zip(cuts,cuts[1:]):
        yield dict(lo=lo,hi=hi,start=max(0,lo-45),end=min(hi+45,duration),file=f'road-{lo:05d}.mp4')


def prepare(day):
    old,folder,meta=day_info(day)
    for tile in blocks(meta['duration']):
        dest=folder/tile['file'];tmp=dest.with_suffix('.tmp.mp4');elapsed=time.monotonic()
        if dest.is_file():continue
        length=tile['end']-tile['start']
        sp.run(['ffmpeg','-nostdin','-v','error','-y','-hwaccel','d3d11va','-hwaccel_output_format','d3d11',
                '-ss',str(tile['start']),'-i',meta['path'],'-t',str(length),'-map','0:v:0','-map','0:a:0',
                '-vf','fps=15,hwdownload,format=nv12,scale=960:540:flags=fast_bilinear,format=yuv420p',
                '-c:v','libx264','-threads','8','-preset','ultrafast','-crf','19','-g','30','-c:a','aac','-b:a','96k',str(tmp)],check=True)
        frames=int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(tmp)]))
        if abs(frames-length*15)>3:raise ValueError((tmp,frames,length))
        tmp.replace(dest)
        print(day,dest.name,frames,round(time.monotonic()-elapsed,1),flush=True)

if __name__=='__main__':
    for day in sys.argv[1:] or DAYS:prepare(day)
