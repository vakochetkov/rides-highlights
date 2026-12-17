"""Score the saved visual index, export source ranges and make local review proxies."""
import csv,json,subprocess as sp,time
import numpy as np
from tokenizers import Tokenizer
from index_ride import ROOT,SOURCE,norm,session
OUT=ROOT/'round2'
# These are queries, not verified labels. Use several synonyms per group.
QUERIES={
 'Passing':['motorcycle POV passing a car beside the rider','a truck close on the side of the road seen from a moving motorcycle','overtaking a line of cars on a two lane road'],
 'Overpass':['a highway overpass crossing above the road','driving under a concrete bridge with pillars','riding across a long bridge over a valley'],
 'Restart':['starting from a traffic light at a road intersection','a motorcycle leaving a parking area onto a road','a motorcycle pulling away from a roadside stop'],
 'Traffic':['a car turning across the road in front of a motorcycle','a busy junction with crossing traffic and pedestrians','a truck or a bus very close on a narrow road','a motorcyclist overtaking other vehicles on a road'],
 'Dirt':['riding along a rough gravel dirt track through woodland','a muddy unpaved forest trail with wheel ruts','a motorcycle on a dusty dirt road in the countryside'],
 'Stop':['motorcycles parked at a scenic roadside viewpoint','motorcycle riders standing together beside their parked bikes','a roadside stop at a petrol station or cafe'],
 'Views':['panoramic landscape of mountains and valleys from a scenic road','a scenic lake or river beside a rural road','a sunny open landscape of rolling fields and hills on the horizon'],
 'Bends':['motorcycle POV leaning into a tight curve on a winding paved road','a banked turn on a twisting mountain road','a curving country road seen from a fast moving motorcycle'],
 'Nature':['a beautiful tree canopy above a road through a dense green forest','a wild animal crossing a country road','a winding road through lush woodland in the sunshine']}
NEG=['an ordinary straight boring highway with empty flat asphalt','a close up of an instrument panel or a helmet blocking the camera','a completely dark blurry photo with nothing visible']

def rank():
    OUT.mkdir(exist_ok=True)
    a=np.load(ROOT/'trial/index.npz'); t=a['pts']; v=a['embeddings'];assert str(a['source'])==str(SOURCE) and int(a['size'])==SOURCE.stat().st_size
    tok=Tokenizer.from_file(str(ROOT/'models/tokenizer.json')); tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    phrases=[p for group in QUERIES.values() for p in group]+NEG
    ids=np.array([e.ids for e in tok.encode_batch(phrases)],np.int64)
    text=norm(session('text_model_quantized.onnx').run(None,{'input_ids':ids})[0]);sim=v@text.T
    z=lambda y:(y-y.mean(axis=0))/(y.std(axis=0)+1e-6)
    base=sim[:,-len(NEG):]; bad=np.maximum(0,z(base).max(axis=1)-1.2)
    quality=sim[:,:-len(NEG)]-base.mean(axis=1,keepdims=True)*.40
    scores={}; j=0
    for label,words in QUERIES.items():
        cols=z(quality[:,j:j+len(words)]);j+=len(words)
        s=.6*cols.max(axis=1)+.4*cols.mean(axis=1)
        scores[label]=.72*s+.14*np.roll(s,1)+.14*np.roll(s,-1)-.4*bad
    duration=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(SOURCE)]))
    # CLIP change is a weak proxy for movement, not GPS or confirmed speed.
    delta=1-(v[:-1]*v[1:]).sum(1)
    changes=np.lib.stride_tricks.sliding_window_view(np.pad(delta,(3,3),mode='edge'),6)
    before=np.median(changes[:,:3],axis=1); after=np.median(changes[:,3:],axis=1)
    transition=np.clip(np.log((after+.005)/(before+.005)),-1.7,1.7)
    scores['Restart']+=1.3*transition
    scores['Stop']-=.8*transition
    scores['Passing']+=.35*np.clip(z(np.r_[delta,0]),-1,2)
    sim_penalty=np.zeros(len(t)); chosen=[]
    def add(label,stamp,rank):
        chosen.append(dict(query=label,rank=rank,sec=round(stamp,3),start=round(stamp-6,3),end=round(stamp+6,3)))
        sim_penalty[abs(t-stamp)<55]=np.inf
    add('Opening',6,1);add('Closing',duration-6,1)
    quotas={'Restart':5,'Stop':5,'Passing':5,'Overpass':3,'Traffic':6,'Views':4,'Nature':4,'Dirt':4,'Bends':4}
    for turn in range(max(quotas.values())):
        for label,count in quotas.items():
            if turn>=count: continue
            values=scores[label]-sim_penalty
            if label=='Restart': values[transition<.25]=-np.inf
            i=int(values.argmax())
            if not np.isfinite(values[i]): continue
            add(label,float(t[i]),turn+1)
            sim_penalty+=np.clip((v@v[i]-.84)*7,0,1.5)+.65*(abs(t-t[i])<300)
    rows=sorted(chosen,key=lambda x:x['start'])
    for r in rows:
        r['file']=f"p{int(r['sec']*1000)}.mp4";r['clock']=time.strftime('%H:%M:%S',time.gmtime(r['sec']))
    (OUT/'picks.json').write_text(json.dumps(rows,indent=2))
    with (OUT/'All candidates.csv').open('w',newline='') as f:
        csv.writer(f).writerows((r['start'],r['end'],r['query']+' candidate') for r in rows)
    return rows

def proxies(rows, out=OUT, reel='First pass.mp4'):
    folder=out/'previews';folder.mkdir(exist_ok=True)
    for r in rows:
        p=folder/r['file'];print(r['clock'],r['query'],flush=True)
        if p.exists(): continue
        tmp=p.with_suffix('.tmp.mp4')
        sp.run(['ffmpeg','-y','-nostdin','-v','error','-ss',str(r['start']),'-i',str(SOURCE),'-t','12','-map','0:v:0','-map','0:a:0','-vf','scale=854:480:flags=fast_bilinear,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','21','-c:a','aac','-b:a','96k','-movflags','+faststart',str(tmp)],check=True)
        tmp.replace(p)
    (out/'concat.txt').write_text(''.join("file 'previews/"+r['file']+"'\n" for r in rows))
    sp.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-i',str(out/'concat.txt'),'-c','copy','-movflags','+faststart',str(out/reel)],check=True)
if __name__=='__main__':proxies(rank())
