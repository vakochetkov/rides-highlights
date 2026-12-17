"""One cumulative review across all passes. Union overlaps, never replace one pass with another."""
from pathlib import Path
import csv,json,subprocess as sp

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'library'
SOURCE=ROOT.parent/'novatek/Movie/20260731_140519_210825.h265.mp4'
PASSES=['trial','round2','round3']


def union(rows):
    groups=[]
    for r in sorted(rows,key=lambda x:x['start']):
        if not groups or r['start']>groups[-1]['end']:
            groups.append(dict(start=r['start'],end=r['end'],labels=[],passes=[],originals=[]))
        g=groups[-1];g['end']=max(g['end'],r['end'])
        if r['query'] not in g['labels']:g['labels'].append(r['query'])
        if r['pass'] not in g['passes']:g['passes'].append(r['pass'])
        g['originals'].append(r)
    return groups


def build():
    OUT.mkdir(exist_ok=True)
    records=[]
    for num,folder in enumerate(PASSES,1):
        for r in json.loads((ROOT/folder/'picks.json').read_text(encoding='utf8')):
            records.append({**r,'pass':num,'preview':'../'+folder+'/previews/'+r['file']})
    groups=union(records)
    for row in groups:
        a,b=row['start'],row['end'];key=f'{round(a*1000)}-{round(b*1000)}'
        row['key']=key;row['seconds']=round(b-a,3)
        first=row['originals'][0]
        if first['end']==b:row['preview']=first['preview']
        else:
            row['preview']=key+'.mp4';path=OUT/row['preview']
            if not path.exists():
                tmp=OUT/'tmp.mp4'
                sp.run(['ffmpeg','-y','-nostdin','-v','error','-ss',str(a),'-i',str(SOURCE),'-t',str(row['seconds']),
                        '-vf','scale=854:480:flags=fast_bilinear,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','21','-c:a','aac','-b:a','96k',str(tmp)],check=True)
                tmp.replace(path)
        if not (OUT/row['preview']).is_file():raise FileNotFoundError(row['preview'])
    (OUT/'ranges.json').write_text(json.dumps(groups,indent=2),encoding='utf8')
    with (OUT/'All rides.csv').open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows((r['start'],r['end'],' / '.join(r['labels'])) for r in groups)
    (OUT/'order.txt').write_text(''.join("file '"+r['preview']+"'\n" for r in groups))
    sp.run(['ffmpeg','-y','-nostdin','-v','error','-f','concat','-safe','0','-i',str(OUT/'order.txt'),'-c','copy','-movflags','+faststart',str(OUT/'Full selection.mp4')],check=True)
    print(len(records),'suggestions',len(groups),'ranges',sum(g['seconds'] for g in groups),'seconds')


def page():
    rows=(OUT/'ranges.json').read_text(encoding='utf8')
    html=(ROOT/'library.template.html').read_text(encoding='utf8').replace('/*ROWS*/',rows.replace('<','\\u003c'))
    (OUT/'Review.html').write_text(html,encoding='utf8')

if __name__=='__main__':
    import sys
    if '--page-only' not in sys.argv:build()
    page()
