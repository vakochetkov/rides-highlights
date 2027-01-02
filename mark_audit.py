"""Report exact cue coverage, not a precision score. Missing labels are not negative votes."""
import json, sys, math
from pathlib import Path
from action_scan import diary,read,OUT
from recovery_motion import ROOT,folder


def validate(payload,exercise):
    a=exercise['origin'];b=a+exercise['length']
    if (payload['version']!=exercise['key'] or payload['day']!=exercise['day'] or
        payload['window']!=[a,b] or not isinstance(payload['marks'],list)):
        raise ValueError('Wrong exercise or source window')
    for m in payload['marks']:
        if not (math.isfinite(m['a']) and a<=m['a']<=b and
                (m['b'] is None or m['a']<m['b']<=b)):
            raise ValueError('Mark outside recording')
    return payload['marks']


def coverage(mark,rows):
    a=mark['a'];b=mark['b'];intervals=sorted((r['a'],r['b']) for r in rows)
    if b is None:
        hits=[(lo,hi) for lo,hi in intervals if lo<=a<hi]
        nearest=min((lo-a if a<lo else hi-a for lo,hi in intervals),key=abs,default=None)
        return dict(hit=bool(hits),nearest_s=0 if hits else (round(nearest,3) if nearest is not None else None))
    cursor=a;total=0
    for lo,hi in intervals:
        total+=max(0,min(hi,b)-max(lo,cursor));cursor=max(cursor,hi)
    return dict(covered_s=round(total,3),duration_s=round(b-a,3))


def audit(path):
    exercise=json.JSONDecoder().raw_decode((ROOT/'story/Mark.html').read_text(encoding='utf8').split('const data=',1)[1])[0]
    marks=validate(read(path),exercise);day=exercise['day'];story=diary(day)
    if story['file']!=exercise['file']:raise ValueError('Source mismatch')
    deep=read(folder(day)/'moments.json')['rows'];extra=read(ROOT/'recovery'/day/'review.json')['rows']
    sets={'fast':[r for r in deep if r['tier']==3], 'deep':[r for r in deep if r['tier']==0],
          'deep_extended':[r for r in deep if r['tier']<=1], 'additions':[r for r in extra if r['tier']==0],
          'diary':[r for r in story['rows'] if r['tier']==0]}
    data=[dict(a=m['a'],b=m['b'],coverage={k:coverage(m,v) for k,v in sets.items()}) for m in marks]
    OUT.mkdir(exist_ok=True);(OUT/'coverage.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    for x in data:print(round(x['a']-exercise['origin'],3),x['coverage'])
    return data

if __name__=='__main__':audit(Path(sys.argv[1]))
