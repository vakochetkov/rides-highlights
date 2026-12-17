"""Validate the coarse stop-based offset against independent GPS bend signatures."""
import csv,sys
from check_turns import OUT,SOURCE,TRACKS,clean,reliable,spans,datetime,timezone,np
from turn_probe import segment,cv2


def bends(tracks,day,parts,offset):
    rows=[]
    for run in tracks:
        ts,lat,lon=np.array(run).T
        h=np.degrees(np.unwrap(np.arctan2(np.diff(lon)*np.cos(np.radians(lat.mean())),np.diff(lat))))
        ts=(ts[:-1]+ts[1:])/2-day
        for i in range(2,len(h)-4):
            k=np.argmin(abs(ts-ts[i]-7));d=h[k]-h[i];mid=(ts[k]+ts[i])/2
            if abs(d)<45:continue
            for a,b,u,v in parts:
                if u+23<mid-offset<v-23:
                    rows.append((abs(d),d,round(a+(mid-offset-u)*(b-a)/(v-u))))
    picked=[]
    for strength,d,t in sorted(rows,reverse=True):
        if all(abs(t-i)>40 for i,_ in picked):picked.append((t,round(d)))
    return picked


def main():
    cv2.setNumThreads(1)
    date=datetime.strptime(SOURCE.name[:8],'%Y%m%d').replace(tzinfo=timezone.utc)
    tracks,stats=clean(next(TRACKS.glob(f'{date.date()}*.gpx')));tracks=reliable(tracks,stats)
    c=np.load(OUT/'clock.npz');parts=list(spans(c['pts'],c['wall'],c['confidence']))
    rows=bends(tracks,date.timestamp(),parts,-10830)
    results=[]
    for t,d in rows:
        file=OUT/f'bend-{t}.npy'
        if not file.exists():
            if '--cached' in sys.argv:continue
            np.save(file,segment(t-22,44))
        y=np.load(file);z=np.nan_to_num(np.clip(y,-8,8));lag=np.arange(-17,18)
        strength=np.array([np.mean(z[6*(18+j):6*(26+j)]) for j in lag])*np.sign(d)
        results.append((t,d,strength));print(t,d,lag[strength.argmax()],round(float(strength.max()),2),flush=True)
    if not results:return
    combined=np.stack([r[-1] for r in results]);mean=combined.mean(axis=0);peak=int(np.argmax(mean))
    print('n',len(results),'peak video delay vs camera minus 10830 s',lag[peak],'s; correct direction',int((combined[:,peak]>0).sum()))
    print('relative lag -17..+17',mean.round(2))
    with (OUT/'turn-check.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['predicted_video_s','gpx_turn_deg','peak_delay_s','signed_support_at_common_delay'])
        w.writerows((t,d,lag[s.argmax()],round(float(s[peak]),3)) for t,d,s in sorted(results))

if __name__=='__main__':main()
