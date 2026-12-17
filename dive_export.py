"""Combine actual upstream selections for review, and map their trims to original time."""
import csv,json,subprocess as sp,sys
from pathlib import Path

base=Path(__file__).resolve().parent/'dive-test'
def export(run,anchors=None,duration=12):
    if anchors is None:anchors=json.loads((base/'anchors.json').read_text())
    detections=json.loads((run/'detections_refined.json').read_text(encoding='utf8'))['detections']
    items=[]
    for det in detections:
        offset=anchors[Path(det['file_name']).stem]
        a,b=det['start_time'],det['end_time']
        if not 0<=a<b<=duration+.05: raise ValueError((a,b))
        pattern=f"{det['clip_id']}_{a:.1f}s-{b:.1f}s_*.mp4"
        hits=list((run/'highlights').glob(pattern))
        if len(hits)!=1: raise ValueError((pattern,len(hits)))
        label=f"Dive Clip {det['quality_score']}/10: {det['subject']}"
        items.append((round(offset+a,3),round(offset+b,3),label,hits[0]))
    items.sort()
    if not items:raise ValueError('No detections')
    with (run/'Dive Clip.csv').open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows(row[:3] for row in items)
    concat=run/'ordered.txt'
    concat.write_text(''.join("file 'highlights/"+i[3].name.replace("'", "'\\''")+"'\n" for i in items),encoding='utf8')
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy','-movflags','+faststart',str(run/'Dive Clip.mp4')], check=True)
    print('Unfiltered Dive Clip selections:',len(items),'seconds:',sum(b-a for a,b,*_ in items))
if __name__=='__main__':export(Path(sys.argv[1]) if len(sys.argv)>1 else max((base/'out/runs').glob('run-*')))
