"""Run under the Butterfly environment. Share decoding/technical evidence, not rankings."""
import copy, json, sys, time
from trip_source import ROOT, DAYS, day_info, blocks


def worker(days):
    sys.path.insert(0,str(ROOT/'runtime/butterfly/src'))
    sys.path.append(str(ROOT/'.vision/Lib/site-packages'))
    import numpy as np
    import cv2
    from butterfly import cli,config,vision
    from butterfly_dml import DirectML
    from hour_vision import embed,rank_vectors
    from specialists import prompt_baseline
    config.apply_preset('bike');cv2.setNumThreads(1)
    model=DirectML(config)
    for day in days:
        old,folder,meta=day_info(day)
        for tile in blocks(meta['duration']):
            path=folder/tile['file'];output=path.with_suffix('.json');cache=path.with_suffix('.npz')
            if output.exists() and cache.exists():continue
            limit=time.monotonic()+1200
            while not path.exists():
                if time.monotonic()>limit:raise TimeoutError(path)
                time.sleep(3)
            started=time.monotonic();origin=tile['start'];duration=tile['end']-origin
            print('Analyse',day,path.name,flush=True)
            # Retain the original signed motion before conversion to shake magnitude.
            original=vision.motion_features;motion=[]
            def capture(flow,fps):
                motion.append(flow.copy());return original(flow,fps)
            vision.motion_features=capture
            try:clip=cli.analyse_clip(path,model,folder/'cache','trip',refresh=True)
            finally:vision.motion_features=original
            if abs(clip.duration-duration)>.2 or len(motion)!=1 or abs(len(motion[0])-duration*6)>3:raise ValueError('Incomplete analysis')
            plain=copy.deepcopy(clip);plain.emb=plain.emb_t=None
            for key in ('semantic','aesthetic','clip_bad'):plain.feats.pop(key)
            picks={}
            for name,c in [('classic',plain),('dml',clip)]:
                cli.score_folder([c]);chosen=cli.select([c],[16]*6,photos='off',slowmo=False)
                picks[name]=[dict(sec=float(origin+p.start+p.src_dur/2),score=float(p.score),label=str(p.reasons)) for p in chosen]
            length=round(len(motion[0])/6)
            vectors=embed(path,length,model.model)
            picks['ride']=[dict(sec=origin+r['start']+8,score=r['score'],label=r['label']) for r in rank_vectors(vectors,8,16)]
            picks['prompt']=prompt_baseline(vectors,origin)
            keys=['sharpness','aesthetic','camera_shake','change','luma','clip_bad','subject_motion']
            np.savez(cache,flow=motion[0],vectors=vectors,**{k:clip.feats[k] for k in keys})
            tmp=output.with_suffix('.tmp.json');tmp.write_text(json.dumps(picks,allow_nan=False));tmp.replace(output)
            print('Finished',day,path.name,round(time.monotonic()-started,2),{k:len(v) for k,v in picks.items()},flush=True)

if __name__=='__main__':worker(sys.argv[1:] or DAYS)
