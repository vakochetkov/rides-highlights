"""Local three-frame cross-check for traffic tracks. Requires trip_check's loopback server."""
import base64,json,time,subprocess as sp,sys
from trip_check import generate,tags,MODEL
from trip_source import DAYS,day_info,blocks


def classify(path,at,method):
    if method=='pass':
        labels=['following then alongside','parked vehicles','oncoming or crossing','no visible pass','uncertain']
        question='Does the camera catch a moving vehicle ahead in the same direction then draw alongside it? Look at its rear and size change, not just presence. A line of cars beside the curb is parked. If only one view shows a car do not infer a pass.'
        offset=3.2
    else:
        labels=['another rider','pedestrian','own motorcycle only','uncertain']
        question='Can you CLEARLY see another motorcycle with a rider or a helmeted motorcyclist outside the camera bike? Ignore the foreground hands, mirrors, instruments and windscreen. Ordinary pedestrians do not count.'
        offset=1.8
    start=max(0,at-offset)
    image=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-ss',str(start),'-i',str(path),'-an',
        '-vf',r'select=eq(n\,0)+eq(n\,27)+eq(n\,54),scale=512:288,tile=1x3','-frames:v','1','-q:v','3','-vcodec','mjpeg','-f','image2pipe','pipe:1'])
    if not image:return 'uncertain'
    schema={'type':'object','properties':{'result':{'type':'string','enum':labels}},'required':['result']}
    response=generate({'images':[base64.b64encode(image).decode()],'think':False,'format':schema,
        'options':{'num_ctx':3072,'num_predict':32,'temperature':0},'prompt':'Three successive motorcycle dashcam frames, earliest at top. '+question})
    try:return json.loads(response['response'])['result']
    except (ValueError,KeyError):return 'uncertain'


def check_tile(folder,tile):
    path=folder/tile['file'];detail=path.with_suffix('.detail.json');out=path.with_suffix('.tracks.json')
    if out.exists():return
    result={}
    for r in json.loads(detail.read_text())['events']:
        if r['method'] not in ('pass','rider'):continue
        result[str(r['sec'])]=classify(path,r['sec']-tile['start'],r['method'])
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(result));tmp.replace(out)
    print(folder.name,path.name,list(result.values()),flush=True)


def run(days):
    if MODEL not in (tags() or []):raise RuntimeError('Start trip_check first')
    for day in days:
        old,folder,meta=day_info(day)
        for tile in blocks(meta['duration']):
            path=folder/tile['file'];detail=path.with_suffix('.detail.json');out=path.with_suffix('.tracks.json')
            if out.exists():continue
            deadline=time.monotonic()+1500
            while not detail.exists():
                if time.monotonic()>deadline:raise TimeoutError(path)
                time.sleep(3)
            check_tile(folder,tile)

if __name__=='__main__':run(sys.argv[1:] or DAYS)
