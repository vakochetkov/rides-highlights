"""Render short local preview reels using identical settings. CSV timestamps stay source-relative."""
import csv,json,subprocess as sp,time
from hour_trial import OUT, VIDEO, SOURCE, START, ROOT

NAMES=['RideHighlights','Butterfly','Butterfly DML']


def render(source,folder,name,rows):
    start=time.perf_counter()
    work=folder/(name+' parts');work.mkdir(exist_ok=True,parents=True)
    files=[]
    for i,r in enumerate(rows):
        a,b=r['start'],r['end']
        if b<=a:raise ValueError('Invalid range')
        part=work/f'{i:02d}.mp4'
        sp.run(['ffmpeg','-nostdin','-y','-v','error','-ss',str(a),'-i',str(source),'-t',f'{b-a:.3f}',
                '-map','0:v:0','-map','0:a:0','-vf','scale=960:540:flags=fast_bilinear,format=yuv420p',
                '-c:v','libx264','-crf','19','-preset','veryfast','-c:a','aac','-b:a','96k','-movflags','+faststart',str(part)],check=True)
        files.append(f"file '{part.name}'\n")
    (work/'order.txt').write_text(''.join(files))
    sp.run(['ffmpeg','-nostdin','-y','-v','error','-f','concat','-i',str(work/'order.txt'),'-c','copy','-movflags','+faststart',str(folder/(name+'.mp4'))],check=True)
    seconds=round(time.perf_counter()-start,2)
    print(name,len(rows),'cuts; render wall',seconds,flush=True)
    return seconds


def equal_picks(info,n):
    # Butterfly caps its candidate pool at eight per single source clip. RideHighlights
    # scores can only decrease after a pick, so top n retains the first n greedy picks.
    return sorted(sorted(info['picks'],key=lambda r:-r['score'])[:n],key=lambda r:r['start'])


def results():
    meta=json.loads((OUT/'source.json').read_text());runs=[]
    raw={name:json.loads((OUT/(name+'.json')).read_text(encoding='utf8')) for name in NAMES}
    n=min(len(r['picks']) for r in raw.values())
    if not n:raise ValueError('No picks')
    for name,info in raw.items():
        if info['input']!=meta['sha256']:raise ValueError('Different source files')
        rows=equal_picks(info,n)
        if any(b['start']<a['end']-.001 for a,b in zip(rows,rows[1:])):raise ValueError('Overlapping picks')
        with (OUT/(name+' matched.csv')).open('w',newline='',encoding='utf8') as f:
            csv.writer(f).writerows((round(START+r['start'],3),round(START+r['end'],3),name+' '+r['label']) for r in rows)
        runs.append(dict(name=name,seconds=info['seconds'],picks=rows))
    return runs


def summary(runs):
    payload=json.dumps(dict(start=START,runs=runs)).replace('<','\\u003c')
    (OUT/'Compare.html').write_text((ROOT/'hour.template.html').read_text(encoding='utf8').replace('/*DATA*/',payload),encoding='utf8')


def main():
    import sys
    runs=results()
    if '--page-only' not in sys.argv:
        times={}
        for run in runs:
            name=run['name']
            times[name]=render(VIDEO,OUT,name,run['picks'])
        (OUT/'render-times.json').write_text(json.dumps(times,indent=2))
        folder=ROOT/'launches';rows=json.loads((folder/'picks.json').read_text())
        render(SOURCE,folder,'Rolling pulls',rows)
    summary(runs)

if __name__=='__main__':main()
