"""Generate chronological, per-file sample reels. No network, chat, LLM or July source reads."""
import argparse, csv, json, subprocess as sp, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from batch_index import ROOT, OUTPUT, media, scan
from batch_gps import assess
from hour_vision import text
from shortlist import QUERIES, NEG
from launches import find as pulls
from encounters import preselect


def visual_candidates(out,idx):
    t,v=idx['pts'],idx['vectors'];light,sharp=idx['quality'].T
    groups={key:QUERIES[key] for key in ['Views','Bends','Nature','Dirt','Overpass','Traffic']}
    groups['Landmark']=['a church and bell tower beside the road','a historic town square with old buildings','a scenic road through a village']
    sim=v@text([p for words in groups.values() for p in words]+NEG).T
    def z(a):return (a-a.mean(axis=0))/(a.std(axis=0)+1e-6)
    neg=sim[:,-len(NEG):];q=z(sim[:,:-len(NEG)]-.4*neg.mean(1,keepdims=True))
    scores={};i=0
    for label,words in groups.items():
        columns=q[:,i:i+len(words)];i+=len(words)
        scores[label]=.6*columns.max(1)+.4*columns.mean(1)
    social,passing=preselect(t,v,json.loads((out/'objects.json').read_text()))
    scores.update({'Riders':social,'Passing':passing})
    # Demote static scenes, don't discard roadside encounters. Do not confuse frame change with GPS.
    motion=np.r_[0,1-(v[1:]*v[:-1]).sum(1)]
    still=np.maximum(motion,np.r_[motion[1:],0])<.02
    penalty=.45*np.maximum(z(neg).max(1)-1.,0)+np.clip(-z(np.log1p(sharp)),0,3)*.28
    penalty+=2*((light<30)|(light>227))
    candidates=[]
    for label,values in scores.items():
        s=np.convolve(z(values),[.14,.72,.14],mode='same')-penalty
        s-=still*(.35 if label in ('Riders','Landmark') else 2.)
        for j in np.argsort(-s)[:120]:
            if s[j]<.65:break
            candidates.append((float(s[j]),label,float(t[j]),int(j),14))
    return candidates


def selection(out,meta,idx,gps,count):
    t=idx['pts'];v=idx['vectors'];wall=idx['wall'];duration=meta['duration']
    if duration<30:raise ValueError('Use a recording of at least 30 seconds')
    # Keep only high-confidence jumps; if the clock font differs, ignore OCR entirely.
    valid=(idx['confidence']>.07)&(wall>=0)
    consistent=np.abs(np.diff(wall-t))<1.1
    jumps=[]
    if consistent.mean()>.85:
        jumps=[(float(t[i]),float(t[i+1])) for i in np.flatnonzero(np.diff(wall-t)>2) if valid[i] and valid[i+1]]
    candidates=visual_candidates(out,idx)
    if gps.get('status')=='estimated':
        for r in pulls(np.load(out/'paired.npy')):
            stamp=(r['low']+r['high'])/2
            candidates.append((3.3+r['score']/100,'Acceleration',stamp,int(abs(t-stamp).argmin()),r['high']-r['low']+10))
    proposals=[];counts={}
    def add(a,b,label):
        proposals.append(dict(start=round(float(a),3),end=round(float(b),3),label=label))
    add(0, min(10,duration/5),'Opening');add(duration-min(10,duration/5),duration,'Closing')
    candidates=[c for c in candidates if 20<=c[2]<=duration-20 and all(c[2]+c[4]/2<=a or c[2]-c[4]/2>=b for a,b in jumps)]
    if candidates:
        base=np.asarray([c[0] for c in candidates],dtype=float);times=np.asarray([c[2] for c in candidates]);indices=[c[3] for c in candidates]
        gap=min(65,duration/count*.45)
        for _ in range(count-2):
            scores=base-np.array([.55*counts.get(c[1],0) for c in candidates])
            j=int(scores.argmax())
            if not np.isfinite(scores[j]):break
            _,label,stamp,frame,length=candidates[j]
            a,b=stamp-length/2,stamp+length/2
            if any(a<r['end'] and b>r['start'] for r in proposals):base[j]=-np.inf;continue
            add(a,b,label+'?');counts[label]=counts.get(label,0)+1
            dist=abs(times-stamp)
            base[dist<gap]=-np.inf
            base-=np.maximum(0,1-dist/(duration/count))*1.4
            base-=np.clip(((v@v[frame])[indices]-.84)*9,0,1.6)
    return sorted(proposals,key=lambda r:r['start'])


def probe(path):
    return float(sp.check_output(['ffprobe','-v','error','-of','csv=p=0','-show_entries','format=duration',str(path)]))


def render(out,meta,rows):
    parts=out/'parts';parts.mkdir(exist_ok=True)
    def clip(row):
        a,b=row['start'],row['end'];path=parts/f'{round(a*1000)}-{round(b*1000)}.mp4'
        if not path.exists():
            tmp=path.with_suffix('.tmp.mp4')
            sp.run(['ffmpeg','-v','error','-nostdin','-y','-threads','5','-ss',str(a),'-i',meta['path'],
                    '-t',str(round(b-a,3)),'-map','0:v:0','-map','0:a:0?','-vf','fps=30,scale=960:540:flags=fast_bilinear,format=yuv420p',
                    '-c:v','libx264','-threads','5','-preset','veryfast','-crf','21','-c:a','aac','-b:a','96k','-movflags','+faststart',str(tmp)],check=True)
            if abs(probe(tmp)-(b-a))>.16:raise ValueError(f'Bad preview: {tmp}')
            tmp.replace(path)
        row['file']=path.relative_to(out).as_posix()
    with ThreadPoolExecutor(2) as pool:list(pool.map(clip,rows))
    (out/'order.txt').write_text(''.join("file '"+r['file']+"'\n" for r in rows))
    tmp=out/'reel.tmp.mp4'
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-i',str(out/'order.txt'),'-c','copy','-movflags','+faststart',str(tmp)],check=True)
    duration=probe(tmp)
    if abs(duration-sum(r['end']-r['start'] for r in rows))>1:raise ValueError('Incorrect reel length')
    tmp.replace(out/'Highlights.mp4')
    with (out/'Suggestions.csv').open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows((r['start'],r['end'],r['label']) for r in rows)
    return duration


def run(source,nets,zone,count):
    out,meta=media(source);scan(out,meta,nets)
    start=time.perf_counter()
    with np.load(out/'index.npz') as data:idx={k:data[k] for k in data.files}
    gps=assess(out,meta,idx,zone)
    rows=selection(out,meta,idx,gps,count or min(40,max(6,round(meta['duration']/600))))
    duration=render(out,meta,rows)
    report=dict(file=out.name,seconds=meta['duration'],gb=round(meta['bytes']/1e9,2),frames=len(idx['pts']),
                indexing=round(float(idx['seconds']),2),export=round(time.perf_counter()-start,2),
                gps=gps['status'],picks=rows,reel=round(duration,2))
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(out.name,len(rows),'clips',round(duration,1),'s, GPS:',report['gps'],'export',report['export'],flush=True)


def page():
    reports=[json.loads(f.read_text(encoding='utf8')) for f in sorted(OUTPUT.glob('*/report.json'))]
    if not reports:raise ValueError('No completed previews')
    payload=json.dumps(reports).replace('<','\\u003c')
    (OUTPUT/'Review.html').write_text((ROOT/'batch.template.html').read_text(encoding='utf8').replace('/*DATA*/',payload),encoding='utf8')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('files',type=Path,nargs='*');ap.add_argument('--zone',type=int,help='local UTC offset in hours; attempt guarded GPS matching')
    ap.add_argument('--count',type=int,help='maximum suggestions per file, including bookends')
    ap.add_argument('--page-only',action='store_true');args=ap.parse_args()
    if args.count is not None and not 2<=args.count<=100:ap.error('Use --count 2..100')
    if not args.files and not args.page_only:ap.error('Supply one or more source files')
    nets={}
    if args.page_only:page()
    else:
        for source in args.files:
            run(source,nets,args.zone,args.count)
            page()
