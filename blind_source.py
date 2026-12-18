"""Prepare four continuous blind-test sources and audit previous reel order. No montage input."""
import csv, hashlib, json, subprocess as sp
from hour_trial import ROOT, SOURCE, START

OUT=ROOT/'blind'
DURATION=90
WINDOWS=(60,2340,2520,3300)  # whole minutes relative to the 03:30 riding hour


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def verify_spans(starts,spans):
    for t in starts:
        if not any(a<=t and t+DURATION<=b for a,b,*_ in spans):
            raise ValueError(f'Window at {t}s might cross a camera pause')


def prepare():
    OUT.mkdir(exist_ok=True)
    meta=json.loads((ROOT/'telemetry'/SOURCE.stem/'estimated-clock.json').read_text())
    if meta['source']!=SOURCE.name:raise ValueError('Clock source mismatch')
    starts=[START+s for s in WINDOWS];verify_spans(starts,meta['estimated_spans'])
    source=dict(name=SOURCE.name,size=SOURCE.stat().st_size,mtime=SOURCE.stat().st_mtime_ns)
    manifest=OUT/'inputs.json'
    if manifest.exists():
        old=json.loads(manifest.read_text())
        if old['source']!=source or starts!=[r['offset'] for r in old['rounds']]:
            raise ValueError('Use a new directory for a changed experiment')
    rounds=[]
    for i,t in enumerate(starts,1):
        path=OUT/f'road-{i}.mp4'
        if not manifest.exists() or not path.exists():
            tmp=OUT/'road.tmp.mp4'
            sp.run(['ffmpeg','-nostdin','-v','error','-y','-ss',str(t),'-i',str(SOURCE),'-t',str(DURATION),
                    '-map','0:v:0','-map','0:a:0','-vf','fps=30,scale=960:540:flags=fast_bilinear,format=yuv420p',
                    '-c:v','libx264','-preset','veryfast','-crf','20','-g','30','-c:a','aac','-b:a','96k',
                    '-movflags','+faststart',str(tmp)],check=True)
            tmp.replace(path)
        frames=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames',
                                '-of','csv=p=0',str(path)])
        if int(frames)!=30*DURATION:raise ValueError('Incomplete video')
        digest=sha(path)
        if manifest.exists() and digest!=old['rounds'][i-1]['sha256']:raise ValueError('Changed test video')
        rounds.append(dict(file=path.name,offset=t,sha256=digest,duration=DURATION))
        print('Reference',i,t,digest[:12],flush=True)
    manifest.write_text(json.dumps(dict(source=source,rounds=rounds),indent=2))
    return rounds


def audit():
    """Check actual reel midpoint pictures against nearby frames in the full source, not just CSV order."""
    import numpy as np
    def frames(file,at,seconds):
        raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-ss',str(at),'-threads','4','-i',str(file),
                             '-t',str(seconds),'-an','-vf','scale=64:36:flags=area,format=gray','-f','rawvideo','pipe:1'])
        return np.frombuffer(raw,np.uint8).reshape(-1,36,64)[:,:32,:].astype(float).reshape(-1,2048)
    report={}
    for name in ['Discoveries','Original three','Joined hour']:
        base=ROOT/'discovery'/name
        with base.with_suffix('.csv').open(encoding='utf8') as f:cuts=[(float(a),float(b)) for a,b,*_ in csv.reader(f)]
        if any(b>c+.001 for (_,b),(c,_) in zip(cuts,cuts[1:])):raise ValueError('Out of order')
        results=[];cursor=0
        for a,b in cuts:
            middle=(a+b)/2
            reel=frames(base.with_suffix('.mp4'),cursor+(b-a)/2,.15)[0]
            reference=frames(SOURCE,middle-.5,1.1)
            error=np.abs(reference-reel).mean(axis=1)
            results.append(dict(source=middle,mean_pixel_error=round(float(error.min()),2)))
            cursor+=b-a
        report[name]=results
        print(name,len(results),'median/worst error',np.percentile([r['mean_pixel_error'] for r in results],[50,100]),flush=True)
    (OUT/'audit.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    import sys
    if '--audit' in sys.argv:audit()
    else:prepare()
