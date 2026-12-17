"""Run Butterfly's bike preset with local CLIP ViT-B/32 via DirectML, not stock PyTorch.
Use runtime/butterfly-env/Scripts/python.exe. No modified upstream checkout or weight downloads.
"""
import sys, time
from hour_trial import BF, ROOT, OUT, VIDEO, CUTS, SEG, prepare, save


class DirectML:
    def __init__(self, config):
        import numpy as np
        from hour_vision import session,text
        self.model=session('vision_model_fp16.onnx',True)
        self.p=len(config.POSITIVE_PROMPTS)
        self.queries=text(config.POSITIVE_PROMPTS+config.NEGATIVE_PROMPTS+[config.AESTHETIC_POS,config.AESTHETIC_NEG])
        self.mean=np.array([.48145466,.4578275,.40821073],np.float32)
        self.std=np.array([.26862954,.26130258,.27577711],np.float32)
        self.n=0
        print(self.model.get_providers(),flush=True)

    def score(self, frames):
        import cv2, numpy as np
        from index_ride import norm
        # Approximate upstream bilinear center-crop preprocessing. Same three interest metrics.
        h,w=frames.shape[1:3];s=224/min(h,w);width,height=round(w*s),round(h*s)
        x,y=(width-224)//2,(height-224)//2
        a=np.stack([cv2.resize(f,(width,height))[y:y+224,x:x+224] for f in frames])
        a=((a.astype(np.float32)/255-self.mean)/self.std).transpose(0,3,1,2).copy()
        e=norm(np.concatenate([self.model.run(None,{'pixel_values':a[j:j+16]})[0] for j in range(0,len(a),16)]))
        sim=e@self.queries.T
        logits=100*sim[:,:-2];probs=np.exp(logits-logits.max(axis=1,keepdims=True));probs/=probs.sum(axis=1,keepdims=True)
        self.n+=len(e)
        if self.n%1024==0:print(self.n,'frames',flush=True)
        return dict(semantic=np.sort(sim[:,:self.p],axis=1)[:,-3:].mean(1),clip_bad=probs[:,self.p:].sum(1),
                    aesthetic=sim[:,-2]-sim[:,-1],embedding=e.astype(np.float16))


def main():
    digest=prepare();start=time.perf_counter()
    sys.path.insert(0,str(BF/'src'));sys.path.append(str(ROOT/'.vision/Lib/site-packages'))
    from butterfly import cli,config
    config.apply_preset('bike');model=DirectML(config)
    clips=cli.analyse_folder(VIDEO.parent,[VIDEO],model,'dml-clip-bike',True,True)
    if model.n!=7200:raise ValueError(f'Expected 7200 frames, got {model.n}')
    cli.score_folder(clips)
    picks=cli.select(clips,cli.plan_durations(CUTS*SEG,SEG,None,0),photos='off',slowmo=False)
    rows=[dict(start=round(float(p.start),3),end=round(float(p.start+p.src_dur),3),score=float(p.score),label=str(p.reasons)) for p in picks]
    save('Butterfly DML',rows,digest,time.perf_counter()-start)

if __name__=='__main__':main()
