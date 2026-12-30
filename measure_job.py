"""Windows: meter a command and its children using a job object and sampled GPU engine counters."""
import ctypes as c
from ctypes import wintypes as w
import json, re, sys, time, subprocess as sp
from pathlib import Path


class Accounting(c.Structure):
    _fields_=[(k,c.c_int64) for k in ('user','kernel','periodUser','periodKernel')]+[(k,w.DWORD) for k in ('faults','total','active','terminated')]


class Raw(c.Structure):
    _fields_=[('status',w.DWORD),('stamp',w.FILETIME),('first',c.c_int64),('second',c.c_int64),('multi',w.DWORD)]


class Item(c.Structure):
    _fields_=[('name',w.LPWSTR),('value',Raw)]


class Meter:
    def __init__(self):
        k=self.k=c.WinDLL('kernel32',use_last_error=True)
        k.CreateJobObjectW.restype=w.HANDLE
        self.job=w.HANDLE(k.CreateJobObjectW(None,None))
        if not self.job or not k.AssignProcessToJobObject(self.job,w.HANDLE(-1)):raise c.WinError(c.get_last_error())
        self.gpu={};self.previous={};self.samples=0
        self.p=c.WinDLL('pdh');self.query=w.HANDLE();self.counter=w.HANDLE()
        self.enabled=(not self.p.PdhOpenQueryW(None,0,c.byref(self.query)) and not self.p.PdhAddEnglishCounterW(self.query,r'\GPU Engine(*)\Running Time',0,c.byref(self.counter)))

    def query_job(self,kind,obj):
        if not self.k.QueryInformationJobObject(self.job,kind,c.byref(obj),c.sizeof(obj),None):raise c.WinError(c.get_last_error())

    def sample(self):
        if not self.enabled:return
        ids=(c.c_size_t*512)();self.query_job(3,ids)
        count=c.cast(ids,c.POINTER(w.DWORD))[1];pids=set(ids[1:count+1])
        if self.p.PdhCollectQueryData(self.query):return
        n=w.DWORD();size=w.DWORD()
        self.p.PdhGetRawCounterArrayW(self.counter,c.byref(size),c.byref(n),None)
        if not size.value:return
        buf=c.create_string_buffer(size.value)
        if self.p.PdhGetRawCounterArrayW(self.counter,c.byref(size),c.byref(n),buf):return
        items=c.cast(buf,c.POINTER(Item));current={}
        for i in range(n.value):
            item=items[i];name=item.name;match=re.match(r'pid_(\d+)_.+_engtype_(.+)',name)
            if not match or int(match[1]) not in pids or item.value.status>1:continue
            counter=item.value.first;current[name]=counter;delta=counter-self.previous.get(name,0)
            if delta>0:self.gpu[match[2]]=self.gpu.get(match[2],0)+delta/1e7
        self.previous=current;self.samples+=1

    def stats(self):
        ac=Accounting();self.query_job(1,ac)
        return dict(cpu_user_s=ac.user/1e7,cpu_kernel_s=ac.kernel/1e7,processes=ac.total,active=ac.active,
                    gpu_samples=self.samples,engine_seconds={k:round(v,3) for k,v in self.gpu.items()})


def run(output,command):
    meter=Meter();start=time.time();proc=sp.Popen(command,stdin=sp.DEVNULL);last=0
    while True:
        meter.sample();now=time.time();code=proc.poll()
        if now-last>10 or code is not None:
            tmp=output.with_suffix('.tmp');tmp.write_text(json.dumps(dict(start=start,wall_s=now-start,exit=code,**meter.stats()),indent=2));tmp.replace(output);last=now
        if code is not None:return code
        time.sleep(1)

if __name__=='__main__':sys.exit(run(Path(sys.argv[1]),sys.argv[2:]))
