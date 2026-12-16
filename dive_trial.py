"""Run upstream Dive Clip against a small, reproducible cross-section. No cloud or music."""
import argparse, os, json, subprocess as sp, sys, time, urllib.request
from pathlib import Path
import yaml

BASE = Path(__file__).resolve().parent
UPSTREAM = BASE / 'dive-clip-tui'
DATA = BASE / 'dive-test'
RUNTIME = BASE / 'runtime'
HOST = '127.0.0.1:11437'
MODEL = 'qwen3-vl:2b-instruct'
SOURCE = BASE.parent / 'novatek/Movie/20260731_140519_210825.h265.mp4'
ENV = dict(os.environ, OLLAMA_HOST=HOST, OLLAMA_VULKAN='1', OLLAMA_NO_CLOUD='1',
           OLLAMA_MODELS=str(RUNTIME/'models'), PYTHONUTF8='1', PYTHONIOENCODING='utf-8',
           NO_PROXY='127.0.0.1,localhost', OLLAMA_KEEP_ALIVE='5m')

def prepare():
    inputs = DATA / 'input'; inputs.mkdir(parents=True, exist_ok=True)
    # 2 fixed bookends, a uniformly chosen mid-ride sample and two previous CLIP hits.
    examples = {'01_open':0, '02_traffic':4974, '03_middle':8510, '04_stop':13586, '05_end':17018.2}
    for name, offset in examples.items():
        file = inputs / (name+'.mp4')
        if file.exists(): continue
        tmp = DATA / ('tmp_'+name+'.mp4')
        sp.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-ss',str(offset),'-i',str(SOURCE),
                '-t','12','-map','0:v:0','-map','0:a:0','-vf','scale=960:540,format=yuv420p','-c:v','libx264',
                '-preset','veryfast','-crf','20','-c:a','aac','-b:a','96k',str(tmp)],check=True)
        tmp.replace(file)
    (DATA/'anchors.json').write_text(json.dumps(examples,indent=2))
    cfg = yaml.safe_load((UPSTREAM/'config.yaml').read_text(encoding='utf8'))
    cfg['general'].update(input_dir=str(inputs), output_dir=str(DATA/'out'))
    cfg['ollama'].update(model=MODEL,host='http://'+HOST,num_ctx=4096,num_predict=256,timeout_seconds=150)
    cfg['vlm']={'provider':'ollama'}
    cfg['scan_parameters'].update(domain='motorcycle',classify_clips='off',coarse_fps=0.25,fine_fps=0.5,
        coarse_scale='640:-2',fine_scale='854:-2',video_encoder='libx264',prefetch_coarse=False,use_ramdisk=False,
        quality_threshold=7,coarse_confidence_threshold=0.65)
    cfg['prescreen'].update(gate_mode='advisory',keyframes_only=False)
    for key in ('music','aftermovie'):
        cfg[key].update(atmosphere='none',music_volume=0.,original_audio_volume=1.,scuba_filter=False)
    cfg['music'].update(download_enabled=False,clip_music=False)
    (DATA/'local.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False),encoding='utf8')

def tags():
    try:
        with urllib.request.urlopen('http://'+HOST+'/api/tags',timeout=2) as res:
            return [m['name'] for m in json.load(res)['models']]
    except OSError: return None

def run():
    owned = None
    try:
        if tags() is None:
            with (DATA/'ollama.log').open('wb') as log:
                owned = sp.Popen([str(RUNTIME/'ollama/ollama.exe'),'serve'],env=ENV,stdout=log,stderr=log,stdin=sp.DEVNULL)
            for _ in range(60):
                if tags() is not None:break
                if owned.poll() is not None: raise RuntimeError('Ollama exited: check ollama.log')
                time.sleep(.5)
        if MODEL not in (tags() or []): raise RuntimeError('No local model: '+MODEL)
        started=time.monotonic()
        sp.run([sys.executable,'-X','utf8','-m','scripts.dive_clip','scan','--config',str(DATA/'local.yaml'),
                '--no-scuba-filter','--atmosphere','none'],env=ENV,cwd=UPSTREAM,check=True)
        print('Upstream wall seconds:',round(time.monotonic()-started,1))
    finally:
        if owned is not None:
            try:
                req=urllib.request.Request('http://'+HOST+'/api/generate',data=json.dumps({'model':MODEL,'keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
                urllib.request.urlopen(req,timeout=15).close()
            except OSError: pass
            owned.terminate(); owned.wait(timeout=15)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare-only', action='store_true'); args=parser.parse_args()
    prepare()
    if not args.prepare_only: run()
