"""Round 3 is supplemental, not a replacement for round 2 or a Dive Clip run."""
import csv, json, time
from collections import Counter
import numpy as np
from traffic_index import ROOT, OUT
from road_events import landmark_scores, peaks
from shortlist import proxies

NOTES={
 'Church?':'Local Qwen + visual search · check landmark',
 'Touring POI?':'CLIP · architecture or scenic viewpoint',
 'Signal start':'Traffic light + low motion then image expansion',
 'Passing?':'Vehicle briefly fills the side of the frame',
 'Close traffic?':'Large vehicles at frame edges in dense traffic',
 'Braking?':'Traffic + decreasing image expansion, not telemetry',
 'Acceleration?':'Traffic + increasing image expansion, not telemetry',
}

def pick():
    data=np.load(OUT/'wide.npz');t=data['pts']
    church,poi=landmark_scores(data['embeddings'])
    old=[r['sec'] for r in json.loads((ROOT/'round2/picks.json').read_text())]
    checks=json.loads((OUT/'landmark_checks.json').read_text())
    events=list(map(tuple,json.loads((OUT/'events.json').read_text())))
    for key,info in checks.items():
        if info['landmark']=='church':
            i=int(key); events.append((float(church[i]),'Church?',float(t[i])))
    for i in peaks(t,poi,24,35,old):
        events.append((float(poi[i]),'Touring POI?',float(t[i])))
    picks=[];used=old.copy()
    # Keep both views of the reported church approach if the model supports them.
    def add(label,ts):
        stamp=round(ts,3)
        if any(abs(u-stamp)<19 for u in used):return False
        used.append(stamp)
        picks.append(dict(query=label,rank=1+sum(r['query']==label for r in picks),why=NOTES[label],
                          sec=stamp,start=round(stamp-6,3),end=round(stamp+6,3),
                          file=f'p{round(stamp*1000)}.mp4',clock=time.strftime('%H:%M:%S',time.gmtime(stamp))))
        return True
    for label,limit in [('Church?',4),('Signal start',6),('Close traffic?',3),('Passing?',3),('Braking?',3),('Acceleration?',3),('Touring POI?',2)]:
        for score,name,ts in sorted(events,reverse=True):
            if label==name and add(name,ts):
                limit-=1
                if not limit:break
    return sorted(picks,key=lambda r:r['start'])

def main():
    rows=pick(); print(Counter(r['query'] for r in rows),flush=True)
    (OUT/'picks.json').write_text(json.dumps(rows,indent=2))
    with (OUT/'Extra candidates.csv').open('w',newline='') as f:
        csv.writer(f).writerows((r['start'],r['end'],r['query']) for r in rows)
    proxies(rows,OUT,'Touring extras.mp4')
    page=(ROOT/'review.template.html').read_text(encoding='utf8')
    (OUT/'Review.html').write_text(page.replace('/*ROWS*/',json.dumps(rows)),encoding='utf8')

if __name__=='__main__':main()
