"""Local storage inventory and CPU/GPU job accounting for the approach review."""
from datetime import datetime
from pathlib import Path
from html import escape
import json, os, shutil

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'approach'


def inventory(root):
    # Logical file sizes. Skip junctions and symlinks rather than following shared installs.
    for entry in os.scandir(root):
        if entry.is_symlink() or entry.is_junction():continue
        if entry.is_dir(follow_symlinks=False):yield from inventory(entry.path)
        elif entry.is_file(follow_symlinks=False):yield Path(entry.path),entry.stat().st_size


def elapsed(jobs):
    total=end=0.
    for a,b in sorted((r['start'],r['start']+r['wall_s']) for r in jobs):
        total+=max(0,b-max(a,end));end=max(end,b)
    return total


def fmt(seconds):
    m,s=divmod(round(seconds),60);h,m=divmod(m,60)
    return f'{h}:{m:02d}:{s:02d}'


def report():
    stamps={f.stem[6:]:json.loads(f.read_text()) for f in sorted((ROOT/'runtime').glob('meter-*.json'))}
    if not stamps:raise ValueError('No job accounting snapshots')
    engines=sorted({k for row in stamps.values() for k in row['engine_seconds']})
    def cpu(x):return x['cpu_user_s']+x['cpu_kernel_s']
    def gpu(x,k):return x['engine_seconds'].get(k,0)
    metrics=[['Stage','Wall','CPU (core time)',*engines,'Exit']]
    for name,x in stamps.items():
        metrics.append([name,fmt(x['wall_s']),fmt(cpu(x)),*[fmt(gpu(x,k)) for k in engines],str(x['exit']) if x['exit']!=None else 'running'])
    jobs=list(stamps.values());wall=elapsed(jobs);core=sum(map(cpu,jobs));totals={k:sum(gpu(x,k) for x in jobs) for k in engines}
    metrics.append(['Total',fmt(wall),fmt(core),*[fmt(totals[k]) for k in engines],''])
    sizes={k:0 for k in ['Originals (outside project)','1080p reels','1080p render cache','Continuous review videos','Analysis, thumbnails & reports','First-pass cache and previews','Other project files incl. June 19–21']}
    for day in ('20260617','20260618'):
        meta=json.loads((OUT/day/'source.json').read_text(encoding='utf8'));sizes['Originals (outside project)']+=meta['bytes']
    for path,size in inventory(ROOT):
        rel=path.relative_to(ROOT).parts;category='Other project files incl. June 19–21'
        if rel[0]=='approach':
            if path.name=='Highlights.mp4':category='1080p reels'
            elif 'renders' in rel:category='1080p render cache'
            elif path.name.startswith('road-') and path.suffix=='.mp4':category='Continuous review videos'
            else:category='Analysis, thumbnails & reports'
        elif rel[0]=='rides' and len(rel)>1 and rel[1][:8] in ('20260617','20260618'):category='First-pass cache and previews'
        sizes[category]+=size
    disk=shutil.disk_usage(ROOT);project=sum(list(sizes.values())[1:]);added=project-sizes['Other project files incl. June 19–21']
    snapshot=dict(as_of=datetime.now().isoformat(timespec='seconds'),logical_bytes=sizes,project_bytes=project,approach_bytes=added,
                  drive=disk._asdict(),wall_seconds=wall,cpu_seconds=core,engine_seconds=totals,stages=stamps)
    (OUT/'Usage.json').write_text(json.dumps(snapshot,indent=2))
    def gb(x):return f'{x/1e9:,.2f} GB'
    def table(rows):return '<table>'+''.join('<tr>'+''.join('<td>'+escape(cell)+'</td>' for cell in row)+'</tr>' for row in rows)+'</table>'
    storage=[['Location','Logical size']]+[[k,gb(v)] for k,v in sizes.items()]+[['June 17–18 generated files',gb(added)],['Whole project',gb(project)]]
    html=f'''<!doctype html><meta charset="utf-8"><title>June 17–18 · local usage</title><style>body{{max-width:1000px;margin:30px auto;padding:0 20px;background:#101719;color:#e6f0ee;font:16px/1.5 system-ui}}td{{padding:6px 12px;border-bottom:1px solid #30454a}}a,tr:first-child,tr:last-child{{color:#87e2c4}}table{{border-collapse:collapse}}small{{color:#bbc6c5}}</style>
    <a href="Review.html">← Review</a><h1>June 17–18 · resource snapshot</h1><p>{snapshot['as_of']} local · {gb(disk.free)} free of {gb(disk.total)} on {ROOT.drive}</p>{table(storage)}
    <h2>Processing · hours:minutes:seconds</h2>{table(metrics)}
    <p>GPU engine time summed across engines: {fmt(sum(totals.values()))}. CPU load averaged {core/max(1,wall):.1f} logical cores while processing.</p>
    <small>Windows job accounting includes child processes. Wall total counts overlapping stages once. GPU numbers are sampled per-process Windows engine counters (about 1 Hz), not exclusive GPU wall time. Short-lived engines can be missed and engines may overlap. 3D includes compute reported as 3D by the driver. Includes metered extraction and render stages, not interactive inspection, overnight idle time or earlier trips. File sizes exclude the original recordings from project totals. Do not remove the continuous videos: the HTML player uses them. Reels and intermediate renders are separate.</small>'''
    (OUT/'Usage.html').write_text(html,encoding='utf8');print(snapshot['as_of'],gb(added),gb(project),gb(disk.free),metrics[-1],totals,flush=True)

if __name__=='__main__':report()
