"""Resumable high-quality June comparison. Uses existing local installs and first-pass indexes."""
import os, subprocess as sp, time
from contextlib import ExitStack
from trip_source import ROOT,DAYS,day_info

VISION=ROOT/'.vision/Scripts/python.exe'
BF=ROOT/'runtime/butterfly-env/Scripts/python.exe'
LOCAL=ROOT/'.venv/Scripts/python.exe'


def run():
    for day in DAYS:day_info(day)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    children={}
    with ExitStack() as files:
        def launch(name,python,*args):
            log=files.enter_context((ROOT/'runtime'/f'trip-run-{name}.log').open('wb'))
            children[name]=sp.Popen([str(python),'-X','utf8','-u',f'trip_{name}.py',*args],cwd=ROOT,
                                    stdin=sp.DEVNULL,stdout=log,stderr=log,env=env)
        try:
            launch('source',VISION);launch('vision',BF);launch('details',VISION);launch('sync',VISION)
            # Both scene and track prompts share one loopback model lifecycle.
            launch('check',LOCAL,'--with-tracks');launch('report',VISION,'--watch')
            while children:
                for name,p in list(children.items()):
                    code=p.poll()
                    if code is None:continue
                    if code:raise RuntimeError(f'{name} failed; see runtime/trip-run-{name}.log')
                    print(name,'finished',flush=True)
                    del children[name]
                if children:time.sleep(5)
        finally:
            for p in children.values():
                if p.poll() is None:sp.run(['taskkill','/PID',str(p.pid),'/T','/F'],check=False)
    print(ROOT/'trip/Review.html')

if __name__=='__main__':run()
