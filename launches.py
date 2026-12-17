"""Review low-speed departures without interpreting missing GPS as a stop or timing a 0–100."""
import csv, json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
TELEMETRY=ROOT/'telemetry/20260731_140519_210825.h265'
OUT=ROOT/'launches'


def find(samples):
    """Keep a low point followed by a sustained rise. Separate camera cuts as well as GPX runs."""
    times,ids,speeds=samples.T
    cut=(np.diff(ids)!=0)|(np.diff(times)>3.1)|(np.diff(times)<=0)
    proposals=[]
    for block in np.split(samples,np.flatnonzero(cut)+1):
        t,_,v=block.T
        for j in np.flatnonzero(v<=40):
            if v[j]>min(v[max(0,j-3):j+4])+1:continue
            k=np.searchsorted(t,t[j]+21,side='right')
            if k-j<6:continue
            # Two successive observations near the target, not just a single spike.
            sustained=np.minimum(v[j:k-1],v[j+1:k]);peak=float(sustained.max())
            if peak<90 or peak-v[j]<52:continue
            target=100 if peak>=100 else 90
            end=j+int(np.flatnonzero(sustained>=target)[0])+1
            if np.min(np.diff(v[j:end+1])) < -5:continue
            # Prefer a lower starting speed and sustained 100+ over sheer peak speed.
            score=target-v[j]-.38*(t[end]-t[j])
            proposals.append(dict(low=float(t[j]),high=float(t[end]),initial=float(v[j]),
                                  target=target,score=float(score),run=int(block[j,1]),
                                  start=round(max(0,float(t[j])-7),3),end=round(float(t[end])+4,3)))
    picks=[]
    for row in sorted(proposals,key=lambda r:-r['score']):
        if all(abs(p['low']-row['low'])>40 for p in picks):picks.append(row)
    return sorted(picks,key=lambda r:r['start'])


def build():
    OUT.mkdir(exist_ok=True)
    samples=np.loadtxt(TELEMETRY/'estimated-pairs.csv',delimiter=',',skiprows=1)
    rows=find(samples)
    # Two July views after long GPS dropouts: keep the earlier video, not invented fixes.
    # Start well before the first low reading so a possible stationary launch is visible.
    for row in rows:
        first=int(np.flatnonzero(samples[:,1]==row['run'])[0])
        if first and samples[first,0]-samples[first-1,0]>30 and row['low']-samples[first,0]<9:
            row['start']=round(max(0,float(samples[first,0])-24),3)
    with (OUT/'Rolling pulls.csv').open('w',newline='',encoding='utf8') as f:
        for row in rows:
            row['label']=f"Rolling pull? ~{row['initial']:.0f} to {row['target']}+ km-h (estimated)"
            csv.writer(f).writerow([row['start'],row['end'],row['label']])
            print(row['start'],row['end'],row['label'])
    (OUT/'picks.json').write_text(json.dumps(rows,indent=2))
    return rows

if __name__=='__main__':build()
