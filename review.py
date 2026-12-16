"""Apply Dive Clip's pre-screen to the review proxies, then write an offline review page."""
import json,sys,time,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'round2'; DIVE=ROOT/'dive-clip-tui'
sys.path.insert(0,str(DIVE))
import yaml
from utils.prescreen import PrescreenConfig,screen_clip

def screen():
    rows=json.loads((OUT/'picks.json').read_text());cfg=PrescreenConfig.from_config(yaml.safe_load((DIVE/'config.yaml').read_text(encoding='utf8')))
    # Evaluate one window per 12-second preview and avoid sparse proxy keyframes.
    from dataclasses import replace
    cfg=replace(cfg,window_duration=12,keyframes_only=False,sample_fps=2)
    trace=[];counts=collections.Counter();start=time.perf_counter()
    for r in rows:
        p=OUT/'previews'/r['file']
        res=screen_clip(p,clip_id=p.stem,config=cfg,intervals=[(0,12)],source_file=p.name)
        rec=res.records[0];counts[rec.action]+=1
        trace.append(dict(anchor=r['sec'],record=rec.model_dump()));r['gate']=rec.action;r['audio']=rec.audio_spike_triggered
    print('Dive Clip pre-screen, 12s proxies:',counts,'runtime',round(time.perf_counter()-start,2))
    (OUT/'dive_trace.json').write_text(json.dumps(trace,indent=2))
    html=(ROOT/'review.template.html').read_text(encoding='utf8').replace('/*ROWS*/',json.dumps(rows))
    (OUT/'Review.html').write_text(html,encoding='utf8')
if __name__=='__main__':screen()
