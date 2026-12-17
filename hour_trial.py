"""One-hour benchmark on a single proxy. No old picks or GPX used by either selector."""
import argparse, csv, hashlib, json, os, re, subprocess as sp, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'hour'
SOURCE = ROOT.parent / 'novatek/Movie/20260731_140519_210825.h265.mp4'
VIDEO = OUT / 'input/ride.mp4'
BF = ROOT / 'runtime/butterfly'
PY = ROOT / 'runtime/butterfly-env/Scripts/python.exe'
START, LENGTH, CUTS, SEG = 12600, 3600, 12, 12


def prepare():
    VIDEO.parent.mkdir(exist_ok=True, parents=True)
    if not VIDEO.exists():
        sp.run(['ffmpeg','-nostdin','-n','-hide_banner','-nostats','-hwaccel','d3d11va',
                '-hwaccel_output_format','d3d11','-ss',str(START),'-i',str(SOURCE),'-t',str(LENGTH),
                '-vf','fps=15,hwdownload,format=nv12,scale=960:540:flags=fast_bilinear,format=yuv420p',
                '-c:v','libx264','-preset','veryfast','-crf','19','-c:a','aac','-b:a','96k',str(VIDEO)],check=True)
    duration = float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(VIDEO)]))
    if abs(duration-LENGTH)>.1: raise ValueError('Incomplete proxy')
    with VIDEO.open('rb') as f: digest = hashlib.file_digest(f,'sha256').hexdigest()
    info = dict(source=SOURCE.name, start=START, seconds=LENGTH, sha256=digest)
    meta = OUT/'source.json'
    if meta.exists() and json.loads(meta.read_text())!=info: raise ValueError('Input changed; start a new trial')
    meta.write_text(json.dumps(info,indent=2))
    return digest


def save(name, rows, digest, elapsed):
    rows = sorted(rows,key=lambda r:r['start'])
    if not rows or not all(0<=r['start']<r['end']<=LENGTH for r in rows):raise ValueError(rows)
    print(name, len(rows), 'cuts, selection wall time',round(elapsed,2),flush=True)
    (OUT/(name+'.json')).write_text(json.dumps(dict(input=digest,seconds=round(elapsed,2),picks=rows),indent=2),encoding='utf8')
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows((round(START+r['start'],3),round(START+r['end'],3),name+' '+r['label']) for r in rows)


def butterfly(digest):
    if [p for p in VIDEO.parent.iterdir() if p.suffix.lower() in ('.mov','.mp4','.m4v')]!=[VIDEO]:
        raise ValueError('Use one input only')
    args = [str(PY),'-X','utf8','-u','-m','butterfly',str(VIDEO.parent),'--preset','bike',
            '--length',str(CUTS*SEG),'--seg',str(SEG),'--dry-run','--no-report','--refresh',
            '--no-clip','--no-slowmo','--no-audio-events','--no-faces','--photos','off']
    start = time.perf_counter()
    env = dict(os.environ,PYTHONPATH=str(BF/'src'),MPLBACKEND='Agg')
    log = OUT/'butterfly.log'
    with log.open('wb') as f:sp.run(args,env=env,stdout=f,stderr=sp.STDOUT,check=True)
    elapsed = time.perf_counter()-start
    rows = [dict(start=float(a),end=float(b),score=float(s),label=label.strip()) for a,b,s,label in
            re.findall(r'^ *\d+ +ride\.mp4 +([\d.]+) +([\d.]+) +([-\d.]+) +(.*)$',log.read_text(encoding='utf8'),re.M)]
    save('Butterfly',rows,digest,elapsed)


def ours(digest):
    start = time.perf_counter()
    from hour_vision import select_ride
    save('RideHighlights',select_ride(VIDEO,OUT,CUTS,SEG),digest,time.perf_counter()-start)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','butterfly','ours','both'])
    action=parser.parse_args().action;digest=prepare()
    if action in ('butterfly','both'):butterfly(digest)
    if action in ('ours','both'):ours(digest)
