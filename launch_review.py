"""Plain acceleration review. GPX assists discovery only; no telemetry widgets or maps."""
import json
from launches import ROOT, OUT


def build():
    rows=json.loads((OUT/'picks.json').read_text())
    for i,r in enumerate(rows):
        r['file']=f'Rolling pulls parts/{i:02d}.mp4'
    template=(ROOT/'launch.template.html').read_text(encoding='utf8')
    (OUT/'Review.html').write_text(template.replace('/*ROWS*/',json.dumps(rows).replace('<','\\u003c')),encoding='utf8')

if __name__=='__main__':build()
