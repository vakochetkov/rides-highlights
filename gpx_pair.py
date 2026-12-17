"""Offline GPX assessment and opt-in pairing. No absolute coordinates in output.
Use one anchor pair per known uninterrupted video span. Never stretch GPS over cuts.
"""
import argparse, csv, json, math, statistics, re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
TRACKS=ROOT.parent/'GPX'
MAX_GAP=15.0

def utc(s):
    dt=datetime.fromisoformat(s)
    if dt.tzinfo is None: raise ValueError('Use ISO time including Z or explicit offset')
    return dt.timestamp()

def iso(t): return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec='seconds')

def distance(a,b):
    la,lo=map(math.radians,a[1:]);lb,ln=map(math.radians,b[1:])
    h=math.sin((lb-la)/2)**2+math.cos(la)*math.cos(lb)*math.sin((ln-lo)/2)**2
    return 12742000*math.asin(math.sqrt(min(1,h)))

def clean(path, max_kmh=250):
    if not math.isfinite(max_kmh) or max_kmh<=0: raise ValueError('Invalid speed cap')
    counts=Counter(); tracks=[]; vmax=max_kmh/3.6
    for segment in ET.parse(path).iterfind('.//{*}trkseg'):
        pts=[]
        for node in segment.iterfind('{*}trkpt'):
            counts['raw']+=1
            try:
                la,lo=float(node.attrib['lat']),float(node.attrib['lon'])
                if not (-90<=la<=90 and -180<=lo<=180) or (la==lo==0): raise ValueError()
                p=utc(node.findtext('{*}time') or ''),la,lo
            except (KeyError,ValueError,OverflowError): counts['invalid']+=1;continue
            if pts and p[0]<=pts[-1][0]: counts['nonmonotonic']+=1;continue
            pts.append(p)
        def jump(a,b):return distance(a,b)>vmax*(b[0]-a[0])
        # Remove isolated out-and-back spikes, then split the trace at any residual
        # implausible edge. Never use the first or last point of a tiny fragment.
        run=[]
        def flush():
            if len(run)>=3: tracks.append(run.copy());counts['used']+=len(run)
            else:counts['isolated']+=len(run)
            run.clear()
        for i,p in enumerate(pts):
            if run and p[0]-run[-1][0]>MAX_GAP: counts['gap']+=1;flush()
            if run and jump(run[-1],p):
                if i+1<len(pts) and jump(p,pts[i+1]) and not jump(run[-1],pts[i+1]):
                    counts['spike']+=1;continue
                counts['impossible_edge']+=1;flush()
            run.append(p)
        flush()
    return tracks,counts

def reliable(tracks,counts,max_dt=3):
    """Conservative second pass before synchronization. Drop stale and catch-up edges,
    rather than interpolating across them or calling them hard braking."""
    accepted=[]
    for points in tracks:
        dt=[b[0]-a[0] for a,b in zip(points,points[1:])]
        rate=[distance(a,b)/seconds for a,b,seconds in zip(points,points[1:],dt)]
        bad=set()
        for i,(seconds,v) in enumerate(zip(dt,rate)):
            if seconds>max_dt:
                counts['late_edges']+=1;bad.add(i)
            if v<.25:
                # An unchanged location might be a real stop. It cannot support motion sync.
                counts['static_edges']+=1;bad.add(i)
                if i+1<len(rate) and rate[i+1]>8:bad.add(i+1)
            if i and abs(rate[i-1]-v)>10*(dt[i-1]+seconds)/2:
                counts['velocity_discontinuities']+=1;bad.update((i-1,i))
        start=0
        for i in sorted(bad)+[len(rate)]:
            group=points[start:i+1]
            if len(group)>=5:accepted.append(group)
            start=i+1
    counts['reliable_fixes']=sum(map(len,accepted))
    return accepted

def speeds(tracks):
    # Distance-derived median; ignore vendor speed fields. No interpolation across segments.
    for k,points in enumerate(tracks):
        raw=[3.6*distance(a,b)/(b[0]-a[0]) for a,b in zip(points,points[1:])]
        for i,p in enumerate(points[1:]):
            yield k,p[0],round(statistics.median(raw[max(i-2,0):i+3]),2)

def pair(events,anchors,duration):
    # Each span has two independent sync observations, not just a filename.
    prev=-1;last_utc=-math.inf; spans=[]
    for a,b,u,v in anchors:
        start,end=utc(u),utc(v)
        if not (0<=a<b<=duration and a>prev and start<end and start>last_utc): raise ValueError('Check order/range of anchors')
        if abs((end-start)-(b-a))>max(2,.002*(b-a)):raise ValueError('Clock mismatch or recording gap: split into smaller spans')
        spans.append((a,b,start,end));prev=b;last_utc=end
    for k,t,s in events:
        for a,b,start,end in spans:
            if start<=t<=end:
                yield round(a+(b-a)*(t-start)/(end-start),3),k,s

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--video',type=Path,default=ROOT.parent/'novatek/Movie/20260731_140519_210825.h265.mp4');ap.add_argument('--track',type=Path);ap.add_argument('--anchors',type=Path);ap.add_argument('--max-kmh',type=float,default=250);args=ap.parse_args()
    if not args.video.is_file():raise FileNotFoundError(args.video)
    day=datetime.strptime(args.video.name[:8],'%Y%m%d').date()
    files=[args.track] if args.track else sorted(TRACKS.glob(f'{day}*.gpx'))
    if len(files)!=1:
        print('No unique same-day track. Skip GPS or explicitly select --track (including adjacent dates).');return
    tracks,counts=clean(files[0],args.max_kmh)
    tracks=reliable(tracks,counts)
    if not tracks:raise ValueError('No usable continuous runs')
    out=ROOT/'telemetry'/args.video.stem;out.mkdir(parents=True,exist_ok=True)
    summary={'track':files[0].name,'counts':dict(counts),'segments':len(tracks),'first_utc':iso(tracks[0][0][0]),'last_utc':iso(tracks[-1][-1][0]),'max_kmh_filter':args.max_kmh}
    times=args.video.parent/'_work'/day.strftime('%Y%m%d')/'files.txt'
    if times.is_file():
        stamps=[datetime.strptime(x,'%Y%m%d%H%M%S') for x in re.findall(r'(\d{14})_',times.read_text())]
        summary.update(camera_files=len(stamps),start_gaps_gt_310s=sum((b-a).total_seconds()>310 for a,b in zip(stamps,stamps[1:])))
    events=list(speeds(tracks));print(summary)
    if args.anchors:
        import subprocess
        duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(args.video)]))
        data=json.loads(args.anchors.read_text());
        if (data['source'],data['track'])!=(args.video.name,files[0].name):raise ValueError('Wrong anchor file')
        matched=list(pair(events,data['spans'],duration))
        if not matched:raise ValueError('No GPS in given spans')
        with (out/'paired.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['video_seconds','run','median_kmh']);w.writerows(matched)
        print('Paired',len(matched),'speed samples (only within confirmed spans)')
    else: print('Not paired: supply confirmed --anchors. No inferred speed labels.')
    with (out/'clean-speeds.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['run','utc','median_kmh']);w.writerows((k,iso(t),s) for k,t,s in events)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__': main()
