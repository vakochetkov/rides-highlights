"""An independent revision: keep the complete diary, extend events and add action."""
from action_scan import OUT,diary
from story_review import DAYS,read,folder,spans_for,blocks,thumbs,export,xml,Path,publish,CATEGORIES


def absorb(rows,change):
    """A replacement must contain the older cut, not merely intersect its peak."""
    a,b=change['a'],change['b'];remaining=[]
    for r in rows:
        if r['a']>=b or r['b']<=a:
            remaining.append(r);continue
        if r['tier']!=0:continue
        if r.get('revised') or not a<=r['a']<r['b']<=b:
            raise ValueError(('Partial overlap',change['title'],r['title']))
        if (a,b)!=(r['a'],r['b']):
            change['choices'].append({k:r[k] for k in ('a','b','t','method','subject','title','note')})
    return sorted([*remaining,change],key=lambda r:r['a'])


def revise(day):
    report=diary(day);src=folder(day);dest=OUT/day;dest.mkdir(exist_ok=True,parents=True)
    meta=read(src/'source.json');spans=spans_for(meta);rows=report['rows']
    for r in rows:r['thumb']=f"../../story/{day}/"+r['thumb']
    changes=[];file=dest/'ranges.json'
    for a,b,title,note in (read(file) if file.exists() else []):
        t=(a+b)/2;tile=next(z for z in blocks(meta['duration']) if z['lo']<=t<z['hi'])
        lo,hi=next((x,y) for x,y in spans if x-.001<=a<b<=y+.001)
        left=round(max(lo,tile['start']),3);right=round(min(hi,tile['end']),3)
        if not left<=a<b<=right:raise ValueError(title)
        subject=CATEGORIES[0] if day=='20260619' or 'station' in title.lower() else CATEGORIES[2]
        r=dict(a=a,b=b,t=t,title=title,note=note,method='revision',revised=True,tier=0,subject=subject,
               choices=[],families=1,left=left,right=right,file=str(src/tile['file']),origin=tile['start'])
        rows=absorb(rows,r);changes.append(r)
    thumbs(dest,changes)
    for r in changes:r['file']=Path(r['file']).name
    report['rows']=rows
    for r in rows:
        if not (src/r['file']).is_file() or not (dest/r['thumb']).is_file():raise ValueError(r['title'])
    export(dest,report);cuts=[(r['a'],r['b'],r['title']) for r in rows if not r['tier']]
    (dest/'Story.xml').write_bytes(xml(Path(meta['path']),meta['duration'],cuts,day+' · Ride diary revised'))
    print(day,len(cuts),'cuts',len(changes),'changes',flush=True)
    return report

if __name__=='__main__':publish([revise(day) for day in DAYS],OUT,revision=True)
