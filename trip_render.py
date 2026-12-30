"""Render the per-day edit directly from the original 1080p recording, not analysis proxies."""
import csv,hashlib,json,subprocess as sp,sys,time
from trip_source import DAYS,day_info


def probe(path):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,nb_frames,r_frame_rate:format=duration','-of','json',str(path)]))
    v=data['streams'][0]
    if (v['width'],v['height'],v['r_frame_rate'])!=(1920,1080,'30/1'):raise ValueError(path)
    return int(v['nb_frames']),float(data['format']['duration'])


def render(day):
    old,folder,meta=day_info(day);report=json.loads((folder/'moments.json').read_text(encoding='utf8'))
    if not report['finished'] or report['gps']['status']=='pending':raise ValueError('Finish day before rendering')
    output=folder/'Highlights.mp4';parts=folder/'renders';parts.mkdir(exist_ok=True)
    rows=[r for r in report['rows'] if not r['tier']];fingerprint=hashlib.sha256((folder/'Shortlist.csv').read_bytes()).hexdigest()
    manifest=folder/'reel.json'
    if output.exists() and manifest.exists() and json.loads(manifest.read_text())['edit']==fingerprint:return
    order=[];total=0;start=time.monotonic()
    for i,r in enumerate(rows):
        a,b=round(r['a']*30),round(r['b']*30);frames=b-a;total+=frames
        path=parts/f'{a}-{b}.mp4';tmp=path.with_suffix('.tmp.mp4')
        if not path.exists():
            sp.run(['ffmpeg','-v','error','-nostdin','-y','-threads','6','-ss',f'{a/30:.8f}','-i',meta['path'],
                    '-t',f'{frames/30:.8f}','-map','0:v:0','-map','0:a:0','-vf','fps=30,format=yuv420p',
                    '-c:v','libx264','-threads','12','-preset','veryfast','-crf','19','-c:a','aac','-b:a','128k',str(tmp)],check=True)
            actual,dur=probe(tmp)
            if abs(actual-frames)>2 or abs(dur-frames/30)>.12:raise ValueError((path,actual,frames,dur))
            tmp.replace(path)
        order.append(f"file 'renders/{path.name}'\n")
        print(day,i+1,len(rows),round(time.monotonic()-start,1),flush=True)
    (folder/'order.txt').write_text(''.join(order));tmp=folder/'reel.tmp.mp4'
    sp.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-i',str(folder/'order.txt'),'-c','copy','-movflags','+faststart',str(tmp)],check=True)
    actual,dur=probe(tmp)
    if abs(actual-total)>3 or abs(dur-total/30)>1:raise ValueError((actual,total,dur))
    sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-threads','8','-i',str(tmp),'-f','null','-'],check=True)
    if fingerprint!=hashlib.sha256((folder/'Shortlist.csv').read_bytes()).hexdigest():raise ValueError('Edit changed; rerun')
    tmp.replace(output);manifest.write_text(json.dumps(dict(edit=fingerprint,frames=actual,seconds=dur,clips=len(rows))))
    print('Validated',day,len(rows),actual,dur,flush=True)

if __name__=='__main__':
    for d in sys.argv[1:] or DAYS:render(d)
