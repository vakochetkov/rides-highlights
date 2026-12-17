"""Identical continuous MP4. Neither selector reads old picks, marker timestamps or GPS.
Compare 12 s windows centered on the best result in each minute. Never invent a Dive hit.
"""
import argparse, csv, hashlib, json, subprocess as sp, time
import numpy as np
from tokenizers import Tokenizer
from index_ride import ROOT, norm, session
from shortlist import QUERIES, NEG

BASE=ROOT/'comparison'
INPUT=BASE/'input/ride.mp4'

def visual():
    # Same camera-facing visual search as the touring pass, but fresh features on this input only.
    queries={**QUERIES,'Landmarks':['a church with a bell tower beside the road','a scenic historic town, castle or monastery','a road passing a cathedral or chapel']}
    phrases=[p for group in queries.values() for p in group]+NEG
    tok=Tokenizer.from_file(str(ROOT/'models/tokenizer.json'));tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    ids=np.array([r.ids for r in tok.encode_batch(phrases)],np.int64)
    text=norm(session('text_model_quantized.onnx').run(None,{'input_ids':ids})[0])
    model=session('vision_model_fp16.onnx',True)
    raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(INPUT),'-an','-vf','fps=1,scale=224:224,format=rgb24','-f','rawvideo','pipe:1'])
    frames=np.frombuffer(raw,np.uint8).reshape(-1,224,224,3)
    mean=np.array([.48145466,.4578275,.40821073],np.float32);std=np.array([.26862954,.26130258,.27577711],np.float32)
    image=[]
    for batch in np.split(frames,15):
        x=((batch.astype(np.float32)/255-mean)/std).transpose(0,3,1,2).copy()
        image.extend(norm(model.run(None,{'pixel_values':x})[0]))
    sim=np.array(image)@text.T
    def z(y):return (y-y.mean(0))/(y.std(0)+1e-6)
    baseline=sim[:,-len(NEG):];q=z(sim[:,:-len(NEG)]-.4*baseline.mean(1,keepdims=True));penalty=.4*np.maximum(0,z(baseline).max(1)-1.2)
    scores=[];j=0
    for label,words in queries.items():
        cols=q[:,j:j+len(words)];j+=len(words)
        s=.6*cols.max(1)+.4*cols.mean(1)
        scores.append(np.convolve(s,[.14,.72,.14],mode='same')-penalty)
    all_scores=np.stack(scores,axis=1)
    return [(i+.5,float(s.max()),list(queries)[int(s.argmax())]) for i,s in enumerate(all_scores)]


def dive_hits(info):
    from dive_export import export
    run=max((BASE/'out/runs').glob('run-*'))
    report=json.loads((run/'detections_refined.json').read_text(encoding='utf8'))
    if report['detections']:
        export(run,{INPUT.stem:info['start']},info['duration'])
    return [((r['start_time']+r['end_time'])/2,r['quality_score'],r['subject']) for r in report['detections']]


def select(hits):
    picks=[]
    for start in (0,60,120):
        candidates=[h for h in hits if start<=h[0]<start+60]
        if not candidates:continue
        # When the model ties, prefer the middle of that same minute, then the earlier result.
        t,score,label=max(candidates,key=lambda h:(h[1],-abs(start+30-h[0]),-h[0]))
        left=round(max(start,min(start+48,t-6)),3)
        picks.append(dict(start=left,end=left+12,anchor=t,label=label,score=score))
    return picks


def render(name,rows):
    # Render from the exact same input with the exact same encoder settings.
    if not rows:return
    filters=[];streams=[]
    for i,r in enumerate(rows):
        trim=f"start={r['start']}:end={r['end']}"
        filters.extend([f'[0:v]trim={trim},setpts=PTS-STARTPTS[v{i}]',f'[0:a]atrim={trim},asetpts=PTS-STARTPTS[a{i}]'])
        streams.append(f'[v{i}][a{i}]')
    filters.append(''.join(streams)+f'concat=n={len(rows)}:v=1:a=1[v][a]')
    sp.run(['ffmpeg','-y','-v','error','-nostdin','-i',str(INPUT),'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','19','-c:a','aac','-movflags','+faststart',str(BASE/(name+'.mp4'))],check=True)


def page(info):
    results=[]
    for name in ('Dive Clip','RideHighlights'):
        path=BASE/(name+'.json')
        if not path.exists() or not (BASE/(name+'.mp4')).exists():return
        data=json.loads(path.read_text(encoding='utf8'))
        if data['input']!=info['sha256'] or not data['picks']:raise ValueError('Mismatched or missing results')
        results.append(dict(name=name,picks=data['picks'],start=info['start']))
    template=(ROOT/'comparison.template.html').read_text(encoding='utf8')
    run=max((BASE/'out/runs').glob('run-*'))
    template=template.replace('NATIVE_PATH',(run/'Dive Clip.mp4').relative_to(BASE).as_posix())
    (BASE/'Compare.html').write_text(template.replace('/*RESULTS*/',json.dumps(results).replace('<','\\u003c')),encoding='utf8')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('name',choices=['RideHighlights','Dive Clip']);args=ap.parse_args()
    info=json.loads((BASE/'source.json').read_text())
    with INPUT.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=info['sha256']:raise ValueError('Comparison video changed')
    start=time.monotonic();hits=visual() if args.name=='RideHighlights' else dive_hits(info);picks=select(hits)
    print(args.name, len(hits),'hits/frames',round(time.monotonic()-start,2),'seconds for scoring or loading',picks,flush=True)
    (BASE/(args.name+'.json')).write_text(json.dumps(dict(input=info['sha256'],picks=picks,hits=hits),indent=2),encoding='utf8')
    with (BASE/(args.name+'.csv')).open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows((round(info['start']+r['start'],3),round(info['start']+r['end'],3),args.name) for r in picks)
    render(args.name,picks)
    page(info)

if __name__=='__main__':main()
