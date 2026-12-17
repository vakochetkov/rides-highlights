"""Upstream CLI, one continuous input. This replaces neither of the original trials."""
import hashlib, json, subprocess as sp
import yaml
import dive_trial as dive

OUT=dive.BASE/'comparison'
START=7650
DURATION=180

def main():
    source=OUT/'input'/'ride.mp4'
    source.parent.mkdir(exist_ok=True,parents=True)
    if not source.exists():
        temp=OUT/'transcode.mp4'
        sp.run(['ffmpeg','-v','error','-nostdin','-y','-ss',str(START),'-i',str(dive.SOURCE),'-t',str(DURATION),
                '-vf','scale=960:540,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','19','-c:a','aac','-b:a','96k',str(temp)],check=True)
        temp.replace(source)
    if list(source.parent.iterdir())!=[source]:raise ValueError('Keep only ride.mp4 in comparison/input')
    with source.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    (OUT/'source.json').write_text(json.dumps(dict(start=START,duration=DURATION,sha256=digest,source=dive.SOURCE.name),indent=2))
    cfg=yaml.safe_load((dive.DATA/'local.yaml').read_text(encoding='utf8'))
    cfg['general'].update(input_dir=str(source.parent),output_dir=str(OUT/'out'))
    cfg['ollama'].update(num_predict=384,host='http://'+dive.HOST,model=dive.MODEL)
    cfg['vlm']={'provider':'ollama'}
    cfg['scan_parameters'].update(coarse_fps=.125,fine_fps=.25,fine_padding_seconds=4,merge_gap_seconds=2)
    (OUT/'local.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False),encoding='utf8')
    dive.DATA=OUT
    dive.run()

if __name__=='__main__':main()
