"""Compile the offline comparison. Atomic incremental snapshots never replace the old review."""
import csv,hashlib,json,time,sys
from itertools import groupby
import cv2
from trip_source import ROOT,OUT,DAYS,APPROACH,day_info,blocks
from trip_rank import METHODS,build

SUBJECTS={'pass':'Passing & traffic','Passing':'Passing & traffic','Traffic':'Passing & traffic','traffic':'Passing & traffic',
          'turn':'Bends','curve':'Bends','Bends':'Bends','speed':'Pace & acceleration','pull':'Pace & acceleration',
          'rider':'Riders & stops','Stop':'Riders & stops','Restart':'Riders & stops','edge':'Bookends',
          'smooth':'Smooth riding','flow':'Smooth riding','classic':'Technical','Overpass':'Landmarks & bridges',
          'Bridge candidate':'Landmarks & bridges','Church candidate':'Landmarks & bridges','Distinctive Architecture':'Landmarks & bridges',
          'Landmarks':'Landmarks & bridges','Possible gravel':'Dirt & gravel','Dirt':'Dirt & gravel','Nature':'Touring','Views':'Touring'}


def thumbs(folder,rows):
    (folder/'thumbs').mkdir(exist_ok=True)
    for name,batch in groupby(rows,key=lambda r:r['file']):
        cap=None
        try:
            for r in batch:
                r['thumb']=f"thumbs/{round(r['t']*1000)}.jpg";target=folder/r['thumb']
                if target.exists():continue
                if cap is None:cap=cv2.VideoCapture(str(folder/name),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,3])
                cap.set(cv2.CAP_PROP_POS_MSEC,1000*(r['t']-r['origin']));ok,img=cap.read()
                if not ok:raise ValueError(f'Unseekable reference {name} at {r["t"]}')
                ok= cv2.imwrite(str(target),cv2.resize(img,(256,144),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,84])
                if not ok:raise IOError(target)
        finally:
            if cap is not None:cap.release()


def export(folder,day):
    for tier,name in enumerate(('Shortlist','Extended')):
        rows=[r for r in day['rows'] if r['tier']<=tier]
        if any(a['b']>b['a'] for a,b in zip(rows,rows[1:])):raise ValueError('Overlapping shortlist')
        tmp=folder/(name+'.tmp')
        with tmp.open('w',newline='',encoding='utf8') as f:
            csv.writer(f).writerows((r['a'],r['b'],r['title']) for r in rows)
        tmp.replace(folder/(name+'.csv'))


def publish(reports,sources):
    complete=all(d in reports and reports[d]['finished'] and reports[d]['gps']['status']!='pending' for d in DAYS)
    status='' if complete else 'Analysis in progress · refresh this page for more roads. '+ '    /    '.join('June '+d[-2:]+': '+(str(round(100*reports[d]['through']/sources[d]))+'%' if d in reports else 'queued') for d in DAYS)
    key='trip-v1-'+hashlib.sha256(json.dumps(sources).encode()).hexdigest()[:16]
    for d,result in reports.items():
        manifest=OUT/d/'reel.json';digest=hashlib.sha256((OUT/d/'Shortlist.csv').read_bytes()).hexdigest()
        result['reel']=bool(manifest.exists() and (OUT/d/'Highlights.mp4').exists() and
                            json.loads(manifest.read_text())['edit']==digest)
        checksum=OUT/d/'Premiere.sha256'
        result['xml']=bool(checksum.exists() and (OUT/d/'Premiere.xml').is_file() and checksum.read_text()==digest)
    data=dict(methods=METHODS,days=[reports[d] for d in DAYS if d in reports],subjects=SUBJECTS,key=key,sources=sources,status=status)
    html=(ROOT/'trip.template.html').read_text(encoding='utf8').replace('/*DATA*/',json.dumps(data,allow_nan=False).replace('<','\\u003c'))
    other='trip' if APPROACH else 'approach'
    label='19–21' if APPROACH else '17–18'
    links=f'<a href="../{other}/Review.html">June {label} ↗</a>' if (ROOT/other/'Review.html').is_file() else ''
    if (ROOT/'recovery/Review.html').is_file():links+=' <a href="../recovery/Review.html">Missed moments ↗</a>'
    if (OUT/'Usage.html').is_file():links+=' <a href="Usage.html">Resources ↗</a>'
    html=html.replace('/*RANGE*/',f'{DAYS[0][-2:]}–{DAYS[-1][-2:]}').replace('<!--LINKS-->',links)
    tmp=OUT/'Review.tmp';tmp.write_text(html,encoding='utf8');tmp.replace(OUT/'Review.html')
    return complete


def make(watch=False):
    cv2.setNumThreads(1);reports={};progress={};jobs={d:day_info(d) for d in DAYS}
    sources={d:m['duration'] for d,(_,_,m) in jobs.items()};deadline=time.monotonic()+4*3600
    while True:
        changed=False
        for day,(old,folder,meta) in jobs.items():
            tiles=list(blocks(meta['duration']));ready=[]
            for tile in tiles:
                p=folder/tile['file']
                if not all(p.with_suffix(s).is_file() for s in ('.json','.detail.json','.check.json','.tracks.json')):break
                ready.append(tile)
            n=len(ready);finished=n==len(tiles);has_clock=(folder/'clock.json').exists()
            if not ready:continue
            notes=folder/'editor.json';revision=notes.stat().st_mtime_ns if notes.exists() else 0
            previous,clock,reviewed=progress.get(day,(0,False,0))
            if previous and (previous==n or (n-previous<3 and not finished)) and clock==has_clock and reviewed==revision:continue
            result=build(day,ready,finished);thumbs(folder,result['rows']);export(folder,result)
            reports[day]=result;progress[day]=(n,has_clock,revision);changed=True
            (folder/'moments.json').write_text(json.dumps(result,allow_nan=False),encoding='utf8')
            print(day,n,'/',len(tiles),'roads',result['gps'],len(result['rows']),'moments',flush=True)
        if changed and publish(reports,sources):print('All days published',flush=True);return
        if not watch:return
        if time.monotonic()>deadline:raise TimeoutError('Review still incomplete; check specialist logs')
        time.sleep(25)

def refresh():
    reports={d:json.loads((OUT/d/'moments.json').read_text(encoding='utf8')) for d in DAYS if (OUT/d/'moments.json').exists()}
    if not reports:raise ValueError('No analyzed roads yet')
    publish(reports,{d:day_info(d)[2]['duration'] for d in DAYS})

if __name__=='__main__':
    if '--page-only' in sys.argv:refresh()
    else:make('--watch' in sys.argv)
