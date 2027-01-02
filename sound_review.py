"""Generate peak-limited listening checks, not an automatically amplified soundtrack."""
from pathlib import Path
import json,subprocess as sp
import numpy as np
from sound_scan import OUT,ROOT,folder
from story_review import read,spans_for


def bursts(x):
    # Require broadband activity in the mid band, not a DC step or steady recorder hum.
    bins=np.flatnonzero((x[:,7]>-65)&(x[:,6]>-68))
    if not len(bins):return []
    groups=np.split(bins,np.flatnonzero(np.diff(bins)>6*4)+1)
    return [dict(a=float(g[0]/4),b=float((g[-1]+1)/4),active=len(g)/4,
                 peak=round(float(x[g,2].max()),1)) for g in groups]


def render(meta,day,start,end):
    out=OUT/day/f'listen-{start}.mp4'
    if not out.exists():
        tmp=out.with_suffix('.tmp.mp4');dur=end-start
        # Do not apply a fixed boost to this source: rare transients approach full scale.
        af=('highpass=f=90,bandreject=f=2000:t=h:w=40,lowpass=f=3900,'
            'volume=43dB,alimiter=limit=0.24:level=0:latency=1:attack=5:release=120,'
            f'afade=t=in:d=0.06,afade=t=out:st={dur-.08}:d=0.08')
        sp.run(['ffmpeg','-v','error','-y','-nostdin','-threads','4','-ss',str(start),'-i',meta['path'],
                '-t',str(dur),'-map','0:v:0','-map','0:a:0','-vf','fps=15,scale=768:432:flags=fast_bilinear',
                '-c:v','libx264','-threads','4','-crf','23','-preset','veryfast','-pix_fmt','yuv420p','-af',af,
                '-c:a','aac','-ar','32000','-b:a','112k','-movflags','+faststart',str(tmp)],check=True)
        tmp.replace(out)
    a=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(out),'-vn','-f','f32le','pipe:1']),'<f4')
    if not abs(len(a)/32000-(end-start))<.1 or np.max(abs(a))>.38:raise ValueError(out)
    return out.name


def publish():
    clips=[];stats=[]
    for day in ('20260617','20260621'):
        meta=read(folder(day)/'source.json');spans=spans_for(meta)
        with np.load(OUT/day/'audio.npz') as z:x=z['x']
        events=bursts(x);stats.append(dict(day=day,seconds=len(x)/4,median=round(float(np.median(x[:,1])),1),bursts=events))
        samples=[(int(e['a'])-3,int(np.ceil(e['b']))+3,'Brief sound above background') for e in events]
        samples+=([(1621-5,1621+7,'Traffic · reference'),(3224,3239,'Passing · reference'),(4249,4261,'At a stop · reference')]
                  if day=='20260617' else [(13823,13838,'Acceleration · reference'),(14073,14087,'Forecourt · reference')])
        print(day,stats[-1],flush=True)
        for a,b,title in sorted(samples):
            t=(a+b)/2
            span=next(((lo,hi) for lo,hi in spans if lo<=t<hi),None)
            if span is None:continue
            a=max(a,int(np.ceil(span[0])));b=min(b,int(span[1]))
            if b-a<2:continue
            file=render(meta,day,a,b);clips.append(dict(day=day,a=a,b=b,title=title,file=day+'/'+file))
    data=dict(clips=clips,stats=stats);(OUT/'sound.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    page=(ROOT/'sound.template.html').read_text(encoding='utf8')
    (OUT/'Sound.html').write_text(page.replace('/*DATA*/',json.dumps(data)),encoding='utf8')

if __name__=='__main__':publish()
