"""Optional: use a local vision model to double-check landmark search hits. No provider calls."""
import base64, json, subprocess as sp, time, urllib.request, zipfile
from dive_trial import BASE, ENV, HOST, MODEL, RUNTIME, tags

OUT=BASE/'round3'

def main():
    # Seconds in source, not in the assembled video. Include hits near both 02:00 and 02:00:00.
    times=[7780,7756,6756,7140,7272,7208,7264,180,104,120,2716,4804,4004,8576,9240,5996,7440]
    owned=None; results={}; endpoint='http://'+HOST+'/api/generate'
    def generate(payload):
        req=urllib.request.Request(endpoint,data=json.dumps({'model':MODEL,'stream':False,**payload}).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=90) as response:return json.load(response)
    try:
        if tags() is None:
            with (OUT/'ollama.log').open('wb') as log:
                owned=sp.Popen([str(RUNTIME/'ollama/ollama.exe'),'serve'],env=ENV,stdout=log,stderr=log,stdin=sp.DEVNULL)
            for _ in range(40):
                if tags() is not None:break
                if owned.poll() is not None:raise RuntimeError('Ollama failed to start')
                time.sleep(.5)
        if MODEL not in (tags() or []):raise RuntimeError('No local model')
        schema={'type':'object','properties':{'landmark':{'type':'string','enum':['church','other','none','uncertain']},'evidence':{'type':'string'}},'required':['landmark','evidence']}
        with zipfile.ZipFile(OUT/'keyframes.zip') as z:
            for t in times:
                # This scan has 4 s GOPs without skipped frames (checked against wide.npz).
                idx=round(t/4)
                img=base64.b64encode(z.read(f'{idx}.jpg')).decode()
                res=generate({'images':[img],'think':False,'format':schema,'options':{'num_ctx':4096,'num_predict':96,'temperature':0},'prompt':'Inspect the background on the left, center and right. Is there a clear church, cathedral or chapel, a different distinctive landmark, or neither? Ordinary buildings and streetlights are not landmarks. If uncertain say uncertain. Give visible features and position in at most 12 words. Do not guess.'})
                try: result=json.loads(res['response'])
                except ValueError: result={'landmark':'uncertain','evidence':'incomplete response'}
                results[idx]=result; print(t,result,flush=True)
                (OUT/'landmark_checks.json').write_text(json.dumps(results,indent=2))
    finally:
        if owned is not None:
            try:generate({'keep_alive':0})
            except OSError: pass
            owned.terminate();owned.wait(timeout=12)

if __name__=='__main__':main()
