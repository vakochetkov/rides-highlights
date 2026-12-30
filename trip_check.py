"""Local visual cross-check for touring landmarks and roadside scenery. Run with .venv."""
import base64, json, subprocess as sp, sys, time, urllib.request
from dive_trial import HOST, MODEL, ENV, RUNTIME, tags
from trip_source import DAYS, day_info, blocks

CATEGORIES=['church','distinctive architecture','bridge','river or lake','forest road','open landscape','dirt road','ordinary road','traffic','obstructed','uncertain']
SCHEMA={'type':'object','properties':{'scene':{'type':'string','enum':CATEGORIES},'evidence':{'type':'string'}},'required':['scene','evidence']}


def generate(payload):
    req=urllib.request.Request('http://'+HOST+'/api/generate',data=json.dumps({'model':MODEL,'stream':False,**payload}).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as response:return json.load(response)


def inspect(path,sec):
    frame=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(sec),'-i',str(path),'-frames:v','1','-vf','scale=768:432','-q:v','3','-f','image2pipe','-vcodec','mjpeg','pipe:1'])
    if not frame:raise ValueError(path)
    out=generate({'images':[base64.b64encode(frame).decode()],'think':False,'format':SCHEMA,
                  'options':{'num_ctx':3072,'num_predict':76,'temperature':0},
                  'prompt':'What stands out beyond the motorcycle cockpit? Check the roadside on both sides and in the distance. Choose the most distinctive clearly visible scene, otherwise ordinary road. Do not infer a landmark from poles, street signs, or ordinary houses. Give visible evidence and position in at most 10 English words.'})
    try:
        x=json.loads(out['response'])
        if x.get('scene') in CATEGORIES:return x
    except ValueError:pass
    return {'scene':'uncertain','evidence':'No usable answer'}


def run(days,with_tracks=False):
    owned=None
    try:
        if tags() is None:
            with (RUNTIME/'trip-ollama.log').open('wb') as log:
                owned=sp.Popen([str(RUNTIME/'ollama/ollama.exe'),'serve'],env=ENV,stdout=log,stderr=log,stdin=sp.DEVNULL)
            for _ in range(60):
                if tags() is not None:break
                if owned.poll() is not None:raise RuntimeError('Local server failed')
                time.sleep(.5)
        if MODEL not in (tags() or []):raise RuntimeError('Missing local model')
        for day in days:
            old,folder,meta=day_info(day)
            for tile in blocks(meta['duration']):
                path=folder/tile['file'];details=path.with_suffix('.detail.json');dest=path.with_suffix('.check.json')
                if dest.exists() and (not with_tracks or path.with_suffix('.tracks.json').exists()):continue
                limit=time.monotonic()+1500
                while not details.exists():
                    if time.monotonic()>limit:raise TimeoutError(path)
                    time.sleep(5)
                if with_tracks:
                    from trip_tracks import check_tile
                    check_tile(folder,tile)
                if dest.exists():continue
                start=time.monotonic();rows=[]
                for r in json.loads(details.read_text())['checks']:
                    rows.append(dict(**r,**inspect(path,r['sec']-tile['start'])))
                tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(rows));tmp.replace(dest)
                print(day,path.name,round(time.monotonic()-start,1),[r['scene'] for r in rows],flush=True)
    finally:
        if owned:
            try:generate({'keep_alive':0})
            except OSError:pass
            owned.terminate();owned.wait(timeout=15)

if __name__=='__main__':
    run([arg for arg in sys.argv[1:] if arg!='--with-tracks'] or DAYS,'--with-tracks' in sys.argv)
