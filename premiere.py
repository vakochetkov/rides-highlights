"""Editable FCP 7 XML handoff for Premiere. Use original media times, never the concatenated preview."""
import argparse, csv, hashlib, json, math, subprocess as sp
from pathlib import Path
import xml.etree.ElementTree as ET
from trip_source import ROOT

FPS=30


def node(parent,name,value=None,**attrs):
    child=ET.SubElement(parent,name,attrs)
    if value is not None:child.text=str(value)
    return child


def rate(parent):
    r=node(parent,'rate');node(r,'timebase',FPS);node(r,'ntsc','FALSE')


def picture(parent):
    info=node(parent,'samplecharacteristics');rate(info)
    for key,val in [('width',1920),('height',1080),('anamorphic','FALSE'),('pixelaspectratio','square'),('fielddominance','none')]:node(info,key,val)


def sound(parent,hz):
    info=node(parent,'samplecharacteristics');node(info,'depth',16);node(info,'samplerate',hz)


def cuts(rows,duration):
    result=[];end=0
    for row in rows:
        a,b,label=row;start,stop=float(a),float(b)
        if not (0<=start<stop<=duration+.001):raise ValueError(f'Outside source: {row}')
        i=round(start*FPS);o=min(round(stop*FPS),math.floor(duration*FPS+.0001))
        if i<end or o<=i:raise ValueError(f'Overlap or empty frame range: {row}')
        result.append((i,o,label));end=o
    if not result:raise ValueError('No cuts')
    return result


def xml(source,duration,rows,title):
    ranges=cuts(rows,duration);length=math.floor(duration*FPS+.0001)
    root=ET.Element('xmeml',version='5');seq=node(root,'sequence',id='sequence-1')
    node(seq,'name',title);node(seq,'duration',sum(b-a for a,b,_ in ranges));rate(seq)
    media=node(seq,'media');video=node(media,'video');picture(node(video,'format'));vt=node(video,'track')
    audio=node(media,'audio');node(audio,'numOutputChannels',2);sound(node(audio,'format'),48000);at=node(audio,'track')
    offset=0
    for j,(a,b,label) in enumerate(ranges,1):
        for kind,track in [('video',vt),('audio',at)]:
            clip=node(track,'clipitem',id=f'{kind}-{j}');node(clip,'name',label);node(clip,'enabled','TRUE')
            node(clip,'duration',length);rate(clip)
            for k,val in [('start',offset),('end',offset+b-a),('in',a),('out',b)]:node(clip,k,val)
            file=node(clip,'file',id='original-1')
            if kind=='video' and j==1:
                node(file,'name',source.name);node(file,'pathurl',source.as_uri());rate(file);node(file,'duration',length)
                tc=node(file,'timecode');rate(tc);node(tc,'string','00:00:00:00');node(tc,'frame',0);node(tc,'displayformat','NDF')
                fm=node(file,'media');vf=node(fm,'video');picture(vf);af=node(fm,'audio');sound(af,32000);node(af,'channelcount',1)
            st=node(clip,'sourcetrack');node(st,'mediatype',kind);node(st,'trackindex',1)
            for typ in ('video','audio'):
                link=node(clip,'link');node(link,'linkclipref',f'{typ}-{j}');node(link,'mediatype',typ);node(link,'trackindex',1);node(link,'clipindex',j)
        offset+=b-a
    ET.indent(root,space='  ')
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'+ET.tostring(root,encoding='utf-8')


def export(folder,csv_path=None):
    m=json.loads((folder/'source.json').read_text(encoding='utf8'));source=Path(m['path']).resolve(strict=True)
    if source.stat().st_size!=m['bytes'] or source.stat().st_mtime_ns!=m['mtime']:raise ValueError('Source changed')
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(source)]))['streams']
    v,a=streams[:2]
    if (v['width'],v['height'],v['r_frame_rate'],int(a['sample_rate']),a['channels'])!=(1920,1080,'30/1',32000,1):
        raise ValueError('Requires this trip’s 1080p30, mono 32 kHz camera media')
    file=csv_path or folder/'Shortlist.csv'
    if csv_path and not file.name.startswith(folder.name+'-'):raise ValueError('Use the dated Kept CSV for this recording')
    out=file.with_suffix('.xml') if csv_path else folder/'Premiere.xml'
    if csv_path and out.exists():raise FileExistsError(out)
    with file.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
    payload=xml(source,float(v['duration']),rows,folder.name+' · '+file.stem)
    ET.fromstring(payload);tmp=out.with_suffix('.xml.tmp');tmp.write_bytes(payload);tmp.replace(out)
    if not csv_path:(folder/'Premiere.sha256').write_text(hashlib.sha256(file.read_bytes()).hexdigest())
    print(out,len(rows),'linked cuts')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('day',choices=['20260617','20260618','20260619','20260620','20260621'])
    parser.add_argument('--csv',type=Path);args=parser.parse_args()
    export(ROOT/('approach' if args.day<'20260619' else 'trip')/args.day,args.csv)
