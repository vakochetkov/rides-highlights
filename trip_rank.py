"""Rank moments, not isolated frames. Keep the raw choices separable for editorial comparison."""
from pathlib import Path
import json
import numpy as np
from trip_source import day_info,blocks
from align_clock import spans
from specialists import turns,pov
from launches import find
from union_review import smooth_windows
from hour_vision import text

# Blind trial identities 1–7 stay stable; correlated methods share a family.
METHODS={
    'ride':('RideHighlights · wide CLIP','visual'), 'smooth':('Smooth riding · GPS + stability','quality'),
    'speed':('GoPro POV · speed signal','dynamics'), 'turn':('Ride Storyteller · bends','dynamics'),
    'classic':('Butterfly · classic CV','quality'), 'dml':('Butterfly · CLIP adapter','visual'),
    'prompt':('AI-autoedit · prompt reference','visual'), 'pass':('Expanding vehicle track','tracking'),
    'rider':('Rider proximity','tracking'), 'traffic':('Close traffic','tracking'),
    'pull':('Rolling acceleration','dynamics'), 'tour':('Touring · local Qwen check','scene'),
    'curve':('Scenic bend · motion + view','motion'), 'flow':('Flow · sustained riding','quality'),
    'edge':('Opening / closing','story'), 'fast':('Previous fast pass','previous'),
    'manual':('Editorial marker','story')}
TITLES={'classic':'Technical pick','dml':'Road & scenery','smooth':'Smooth riding','speed':'Sustained pace',
        'turn':'Bend','prompt':'Touring view','pass':'Possible overtake','rider':'Riders nearby','traffic':'Close traffic',
        'pull':'Acceleration','curve':'Scenic bend','flow':'Flowing road'}
WEIGHTS={'pass':2.3,'rider':2.2,'pull':3.4,'curve':1.85,'turn':1.5,'smooth':1.25,'speed':1.3,
         'tour':1.9,'ride':1.2,'classic':.65,'dml':1.,'prompt':.85,'traffic':.9,'flow':.8,'edge':20,'manual':8}
LENGTH={'pass':(10,7),'rider':(11,11),'traffic':(8,7),'turn':(10,10),'speed':(11,11),
        'smooth':(10,10),'tour':(10,8),'curve':(10,10),'flow':(10,10)}


def camera_spans(idx,duration):
    # Do not mask the ending just because the last GOP stops a fraction early.
    p=[(a,b) for a,b,u,v in spans(idx['pts'],idx['wall'],idx['confidence'])]
    if not p:raise ValueError('No continuous OCR spans')
    if p[0][0]<4:p[0]=(0,p[0][1])
    if duration-p[-1][1]<5:p[-1]=(p[-1][0],duration)
    return p


def gps_events(folder,meta,clock):
    if clock.get('status')!='estimated':return [],np.empty((0,3))
    if clock['source']!=folder.name:raise ValueError('Wrong trip clock')
    paired=np.load(folder/'paired.npy');total=meta['duration'];rows=[]
    for r in turns(0,total,22,clock):
        if r['speed']>=22:rows.append(('turn',r['sec'],min(1,r['score']/90),r['label']+' · GPS direction change'))
    for r in pov(0,total,Path(meta['path']),clock):
        rows.append(('speed',r['sec'],min(1,r['score']),'Speed peak in one continuous GPS run'))
    for r in find(paired):
        stamp=(r['low']+r['high'])/2
        rows.append(('pull',stamp,1.,'Sustained increase from low speed · not a timed start',None,(r['start'],r['end'])))
    return rows,paired


def spaced(rows,count,gap):
    chosen=[]
    for r in sorted(rows,key=lambda a:-a['score']):
        if all(abs(r['sec']-p['sec'])>=gap for p in chosen):chosen.append(r)
        if len(chosen)>=count:break
    return chosen


def local_choices(tile,path,paired,queries):
    data=np.load(path.with_suffix('.npz'));v=data['vectors'];origin=tile['start'];n=len(v)
    def inside(t):return tile['lo']<=t<tile['hi']
    def sec_mean(k,rate=10):
        x=data[k];return np.pad(x,(0,max(0,n*rate-len(x))),mode='edge')[:n*rate].reshape(n,rate).mean(1)
    change=sec_mean('change');shake=sec_mean('camera_shake');motion=sec_mean('subject_motion')
    quality=np.clip((sec_mean('sharpness')-240)/680,0,1)*np.clip((sec_mean('luma')-30)/45,0,1)
    quality*=1-.55*np.clip((shake-.085)/.1,0,1)
    # A semantic 'bend' alone is weak. Require signed flow sustained for several seconds.
    flow=-data['flow'][:,0];flow=np.pad(flow,(0,max(0,6*n-len(flow))))[:6*n].reshape(n,6)
    pan=np.median(np.clip(flow,-5,5),axis=1)
    view=v@queries.T;z=(view-view.mean(0))/(view.std(0)+1e-6)
    scenic=z[:,:3].max(1)-.4*z[:,3:].max(1)
    def avg(x,w):return np.convolve(x,np.ones(w)/w,mode='same')
    bend=avg(scenic,7)+.9*np.minimum(2,abs(avg(pan,6)))+avg(quality,7)
    movement=avg(change,10);stable=avg(quality-.9*shake+.4*scenic,12)
    choices=[]
    for method,s,allowed,note in [('curve',bend,(abs(avg(pan,6))>.45)&(avg(scenic,7)>.2)&(movement>12),'Curved road prompts + sustained lateral motion'),
                                  ('flow',stable,(movement>16)&(avg(motion,12)>.09)&(avg(shake,12)<.085),'Moving scene · low camera jitter, no speed inference')]:
        rows=[dict(sec=origin+i+.5,score=float(s[i])) for i in np.flatnonzero(allowed) if inside(origin+i+.5)]
        for rank,r in enumerate(spaced(rows,3,65)):choices.append((method,r['sec'],1.-rank*.22,note))
    if len(paired):
        sm=smooth_windows(data,paired,origin,n)
        for rank,r in enumerate(spaced([a for a in sm if inside(a['sec'])],3,75)):
            choices.append(('smooth',r['sec'],1.-rank*.22,'Consistent movement + low shake and detail'))
    for method,rows in json.loads(path.with_suffix('.json').read_text()).items():
        for rank,r in enumerate(spaced([r for r in rows if inside(r['sec'])],5,30)):
            title=r['label'] if method=='ride' else None
            choices.append((method,r['sec'],1.-rank*.17,r['label'],title))
    details=json.loads(path.with_suffix('.detail.json').read_text())
    track_file=path.with_suffix('.tracks.json')
    reviews=json.loads(track_file.read_text()) if track_file.is_file() else {}
    for r in details['events']:
        method=r['method'];scale={'pass':8,'rider':4,'traffic':4}[method]
        check=reviews.get(str(r['sec']),'uncertain');strength=min(1.,r['score']/scale);note=r['detail']
        if method in ('pass','rider'):
            note+=' · three-frame check: '+check
            if check in ('another rider','following then alongside'):strength+=1.25
            elif method=='pass' and check in ('no visible pass','uncertain'):
                # Keep disputed tracks available, but demote parked-car false positives.
                x=paired[abs(paired[:,0]-r['sec'])<4,2]
                moving=len(x)>=4 and np.median(x)>55
                # Without a speed fix, use sustained change around the vehicle, not a speed claim.
                j=int(r['sec']-origin);sl=slice(max(0,j-5),j+6)
                road_motion=not len(x) and np.median(change[sl])>19 and np.median(motion[sl])>.13
                strength+=.6 if moving else -.08 if road_motion else -1.65
                choices.append((method,r['sec'],strength,note,'Passing candidate' if moving else 'Vehicle alongside'))
                continue
            else:continue
        choices.append((method,r['sec'],strength,note))
    checks=json.loads(path.with_suffix('.check.json').read_text())
    for r in checks:
        scene=r['scene']
        # A lone generated caption can invent water, gravel or a tower on an ordinary through road.
        expected={'church':('church','distinctive architecture'),'landmark':('church','distinctive architecture','bridge','river or lake'),
                  'gravel':('dirt road',),'scenery':('river or lake','forest road','open landscape','bridge')}
        if scene not in expected[r['type']]:continue
        title={'river or lake':'Roadside view','dirt road':'Possible gravel','church':'Church candidate','bridge':'Bridge candidate'}.get(scene,scene.title())
        choices.append(('tour',r['sec'],min(1,r['score']/3),'Local still check: '+str(r['evidence'])[:120],title))
    return choices,v,quality,change,details['windows'],len(checks)


def constrain(choice,parts):
    method,t,strength,note,*extra=choice
    title=(extra[0] if extra else None) or TITLES.get(method,method)
    pre,post=LENGTH.get(method,(8,8))
    a,b=extra[1] if len(extra)>1 else (t-pre,t+post)
    for lo,hi in parts:
        if lo<=t<=hi:
            a=max(a,lo);b=min(b,hi)
            if b-a<(5 if method=='edge' else 10):return None
            return dict(method=method,t=round(float(t),3),a=round(float(a),3),b=round(float(b),3),
                        title=title,note=note,strength=float(strength),left=lo,right=hi)
    return None


def group(picks):
    # Do not use transitive merging: a chain of peaks must not swallow a whole road.
    groups=[]
    for p in sorted(picks,key=lambda p:p['t']):
        if groups and groups[-1][0]['left']==p['left'] and p['t']-groups[-1][0]['t']<=13 and p['method']!='edge' and groups[-1][0]['method']!='edge':
            groups[-1].append(p)
        else:groups.append([p])
    return groups


def compose(groups,vectors,quality,change):
    road,parking,cockpit=text(['a dashcam photo riding forward on the road','a building or wall in a parking lot',
                               'a closeup of the dashboard and handle bars of a parked motorcycle'])
    visible=vectors@np.stack([road-parking,road-cockpit]).T
    rows=[]
    for g in groups:
        def weight(r):
            val=WEIGHTS[r['method']]+.8*r['strength']
            if r['method']=='tour' and r['title'] in ('Church candidate','Distinctive Architecture'):val+=1.
            if r['method']=='ride' and r['title'] in ('Passing','Traffic','Restart','Stop'):val-=.42
            return val
        main=max(g,key=weight);t=main['t'];i=min(int(t),len(quality)-1);method=main['method']
        left=max(0,i-6);right=min(len(quality),i+7);q=float(np.median(quality[left:right]));motion=float(np.median(change[left:right]))
        families={METHODS[r['method']][1] for r in g}
        score=weight(main)+.65*min(3,len(families)-1)+q
        if motion<9 and method not in ('tour','rider','edge'):score-=2.5
        view=np.mean(visible[left:right],0)
        if method not in ('edge','rider','pull'):
            score-=max(0.,(.042-view[0])*65)+max(0.,(.022-view[1])*70)
        if method=='pull':score+=1.5
        if method=='pass' and main['title']=='Vehicle alongside':score-=1.6
        if method in ('pass','rider','pull','turn','curve','tour'):
            a=max(main['left'],main['a']-2);b=min(main['right'],main['b']+2)
        else:a,b=main['a'],main['b']
        if method=='edge':a,b=main['a'],main['b']
        # Average the approach and exit too; don't deduplicate on a single truck or road sign.
        vec=vectors[left:right].mean(0);vec=vec/max(np.linalg.norm(vec),1e-6)
        rows.append(dict(a=round(a,3),b=round(b,3),t=t,title=main['title'],method=method,score=score,
                         families=len(families),choices=g,left=main['left'],right=main['right'],vector=vec))
    return rows


def select(rows,count,gap):
    if not rows:return []
    vectors=np.stack([r['vector'] for r in rows]);times=np.array([r['t'] for r in rows]);values=np.array([r['score'] for r in rows],float)
    a=np.array([r['a'] for r in rows]);b=np.array([r['b'] for r in rows]);chosen=[]
    # Penalize only the most similar selected view. Adding a penalty for every
    # previous road progressively excluded almost the entire second half of a day.
    similarity=np.zeros(len(rows));repetition=np.zeros(len(rows))
    for _ in range(count):
        j=int(values.argmax());r=rows[j]
        if not np.isfinite(values[j]) or values[j]<.5:break
        chosen.append(j)
        dist=abs(times-r['t']);values[((a<r['b'])&(b>r['a']))|(dist<gap)]=-np.inf
        values-=np.maximum(0,1-dist/(gap*3))*.8
        new=np.maximum(similarity,np.clip((vectors@vectors[j]-.87)*9,0,1.4))
        values-=new-similarity;similarity=new
        new=np.minimum(1.6,repetition+np.array([.32 if x['title']==r['title'] else 0 for x in rows]))
        values-=new-repetition;repetition=new
    return chosen


def build(day,tiles,finished):
    old,folder,meta=day_info(day);total=meta['duration'];end=tiles[-1]['hi'];parts=camera_spans(np.load(old/'index.npz'),total)
    clock=json.loads((folder/'clock.json').read_text()) if (folder/'clock.json').exists() else {'status':'pending'}
    events,paired=gps_events(folder,meta,clock)
    queries=text(['a country road curving through beautiful woodland','a scenic winding road through open countryside',
                  'a motorcycle leaning into a bend on a paved road','stopped at a busy town intersection','the motorcycle dashboard blocks the view'])
    series=[[],[],[]];windows=checks=0
    for tile in tiles:
        choices,v,q,c,n,k=local_choices(tile,folder/tile['file'],paired,queries)
        events.extend(choices);windows+=n;checks+=k
        for store,x in zip(series,(v,q,c)):
            store.append(x[tile['lo']-tile['start']:round(tile['hi']-tile['start'])])
    events.append(('edge',5,1,'First continuous seconds','Opening',(0,12)))
    if finished:
        lo,hi=parts[-1];events.append(('edge',hi-3,1,'Last continuous seconds','Closing',(max(lo,hi-12),hi)))
    markers=folder/'markers.json'
    if markers.is_file():
        for a,b,title in json.loads(markers.read_text(encoding='utf8')):
            if not 0<=a<b<=total or b-a>40:raise ValueError('Invalid editorial range')
            if b<=end:events.append(('manual',(a+b)/2,1.,'Editorial marker from local source inspection',title,(a,b)))
    candidates=[p for choice in events if choice[1]<end and (p:=constrain(choice,parts))]
    rows=compose(group(candidates),*[np.concatenate(x) for x in series]);hours=end/3600
    # Give each half-hour a route anchor before spending the remaining budget on standout sequences.
    for lo in range(0,int(end),1800):
        pool=[r for r in rows if lo<=r['t']<lo+1800 and r['method']!='edge']
        if pool:max(pool,key=lambda r:r['score'])['score']+=1.5
    # Optional local visual QC notes affect priority and captions, never delete method proposals.
    notes=folder/'editor.json'
    if notes.exists():
        for change in json.loads(notes.read_text(encoding='utf8')):
            for r in rows:
                if abs(change['t']-r['t'])<=change.get('radius',1):
                    if 'title' in change:r['title']=change['title']
                    r['score']+=change.get('adjust',0)
    featured=select(rows,max(3,round(hours*9)),45)
    # Broader second shelf keeps distinct specialist hits outside the first edit.
    for j in featured:rows[j]['score']+=50
    shelf=set(select(rows,round(hours*34)+2,23))|set(featured)
    for i,r in enumerate(rows):
        del r['vector'],r['score'];r['tier']=0 if i in featured else 1 if i in shelf else 2
    for oldpick in json.loads((old/'report.json').read_text())['picks']:
        a,b=oldpick['start'],oldpick['end'];t=(a+b)/2
        if b>end:continue
        left,right=next(((lo,hi) for lo,hi in parts if lo<=a and b<=hi),(a,b))
        rows.append(dict(a=a,b=b,t=t,title=oldpick['label'],method='fast',tier=3,families=0,choices=[],left=left,right=right))
    for r in rows:
        r['key']=r['method']+':'+str(r['t']);r['a']=round(r['a'],3);r['b']=round(r['b'],3)
        # A single reference for all competing cuts, including adjacent method alternatives.
        tile=next(x for x in tiles if x['lo']<=r['t']<x['hi']);r['file']=tile['file'];r['origin']=tile['start']
        r['left']=round(max(tile['start'],r['left']),3);r['right']=round(min(tile['end'],r['right']),3)
        if not r['left']<=r['a']<r['b']<=r['right']:raise ValueError(r)
        for option in r['choices']:
            del option['strength'],option['left'],option['right']
            if not r['left']<=option['a']<option['b']<=r['right']:raise ValueError(option)
    if len({r['key'] for r in rows})!=len(rows):raise ValueError('Duplicate review key')
    gps={k:clock[k] for k in ('status','used','agree') if k in clock}
    return dict(day=day,file=old.name,seconds=total,through=end,finished=finished,gps=gps,windows=windows,checks=checks,
                rows=sorted(rows,key=lambda r:r['a']))
