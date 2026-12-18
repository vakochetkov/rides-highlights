"""Fresh full-width 1 Hz CLIP pass. No previous selections, GPS or telemetry."""
import subprocess as sp
import numpy as np
from tokenizers import Tokenizer
from index_ride import ROOT, norm, session
from shortlist import QUERIES, NEG


def embed(video,expected_frames=3600,model=None):
    if model is None:model=session('vision_model_fp16.onnx', True)
    print('Provider',model.get_providers(),flush=True)
    mean=np.array([.48145466,.4578275,.40821073],np.float32)
    std=np.array([.26862954,.26130258,.27577711],np.float32)
    vectors=[]
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(video),'-an','-vf','fps=1,scale=224:224,format=rgb24','-f','rawvideo','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        while buf:=proc.stdout.read(16*224*224*3):
            images=np.frombuffer(buf,np.uint8).reshape(-1,224,224,3)
            pixels=((images.astype(np.float32)/255-mean)/std).transpose(0,3,1,2).copy()
            vectors.extend(norm(model.run(None,{'pixel_values':pixels})[0]))
            if len(vectors)%400==0:print(len(vectors),'frames',flush=True)
        if proc.wait():raise ValueError('Decode failed')
    if len(vectors)!=expected_frames:raise ValueError('Unexpected frame count')
    return np.stack(vectors)


def text(phrases):
    tok=Tokenizer.from_file(str(ROOT/'models/tokenizer.json'))
    tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    ids=np.array([r.ids for r in tok.encode_batch(phrases)],np.int64)
    return norm(session('text_model_quantized.onnx').run(None,{'input_ids':ids})[0])


def select_ride(video,out,cuts,seg):
    v=embed(video)
    np.save(out/'fresh-clip.npy',v)
    return rank_vectors(v,cuts,seg)


def rank_vectors(v,cuts,seg):
    groups={**QUERIES,'Landmarks':['a church with a bell tower beside a road','a scenic village or historic monument']}
    sim=v@text([p for g in groups.values() for p in g]+NEG).T
    def z(x):return (x-x.mean(0))/(x.std(0)+1e-6)
    bad=sim[:,-len(NEG):]
    q=z(sim[:,:-len(NEG)]-.4*bad.mean(1,keepdims=True))
    penalty=.4*np.maximum(0,z(bad).max(1)-1.2)
    scores=[];j=0
    for words in groups.values():
        cols=q[:,j:j+len(words)];j+=len(words)
        s=.6*cols.max(1)+.4*cols.mean(1)
        scores.append(np.convolve(s,[.14,.72,.14],mode='same')-penalty)
    scores=np.stack(scores,axis=1)
    t=np.arange(len(v))+.5
    scores[(t<seg/2)|(t>len(v)-seg/2)]=-np.inf
    rows=[]
    for _ in range(cuts):
        i,label=np.unravel_index(scores.argmax(),scores.shape)
        if not np.isfinite(scores[i,label]):break
        rows.append(dict(start=float(t[i]-seg/2),end=float(t[i]+seg/2),label=list(groups)[label],score=float(scores[i,label])))
        scores[abs(t-t[i])<55]=-np.inf
        scores-=np.clip((v@v[i]-.84)*7,0,1.5)[:,None]
        scores[:,label]-=.55
    return rows
