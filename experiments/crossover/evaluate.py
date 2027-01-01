"""Host-only split construction, original restricted worker, visible training feedback."""
import base64
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
from pathlib import Path
import secrets
import sys
import time
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,TASK,RECORD,CORE,check,files,load,obj,sha,seal
sys.path.insert(0,str(CORE/"scripts"))
import run as runner

COUNTS = {"train":(80,20),"valid":(80,20),"blind":(300,300),"offline":(10,10),
          **{f"confirm{k}":(30,0) for k in range(1,4)}}


@lru_cache(None)
def task():
    return runner.load_task(TASK)


def source(name):
    if name=="base":
        return TASK/"baseline.py"
    return RECORD/name[0]/(name[1:]+".py")


def casefile(group):
    return ROOT/"cases"/(group+".json")


def cases(group):
    return load(casefile(group))["games"]


def modes(group):
    stress,standard = COUNTS[group]
    return ["stress"]*stress+["standard"]*standard


def draw(group=None):
    seal("task")
    seeds = set(range(100))
    seen = {task().make(s,v).case_id for s in seeds for v in ("stress","standard")}
    for p in sorted((ROOT/"cases").glob("*.json")):
        k = p.stem
        seal("cases-"+k)
        batch = cases(k)
        check([g[0] for g in batch]==modes(k),"count")
        for v,s,c in batch:
            check(s not in seeds and c not in seen and task().make(s,v).case_id==c,"overlap")
            seeds.add(s)
            seen.add(c)
    if not group or casefile(group).exists():
        return
    before = {"train":"task","valid":"shortlist","blind":"freeze","offline":"delivery"}
    seal(before.get(group,"pair-"+group[-1]))
    batch = []
    for v in modes(group):
        continuous = group=="offline" and batch and batch[-1][0]==v
        for _ in range(100):
            s = batch[-1][1]+1 if continuous else secrets.randbits(63)
            c = task().make(s,v).case_id
            if s not in seeds and c not in seen:
                break
            check(not continuous,"need unique block")
        else:
            raise RuntimeError("insufficient case space")
        seeds.add(s)
        seen.add(c)
        batch.append([v,s,c])
    obj(casefile(group),dict(time=time.time_ns(),games=batch))
    seal("cases-"+group,[casefile(group)])


def out(group,name):
    return ROOT/"results"/group/(name+".json")


def rows(group,name):
    raw = load(out(group,name))
    check(raw["source"]==sha(source(name)) and raw["cases"]==sha(casefile(group)),"identity")
    return raw["records"]


def visible(name):
    return [dict(index=i,**{k:r[k] for k in ("variant","status","score","frames")})
            for i,r in enumerate(rows("train",name))]


class TimedWorker(runner.Worker):
    def __init__(self,*args):
        self.begin = time.perf_counter_ns()
        super().__init__(*args)

    def receive(self):
        result = super().receive()
        if not hasattr(self,"cold"):
            self.cold = (time.perf_counter_ns()-self.begin)//1000
        return result

    def close(self):
        global resources
        info = Path(f"/proc/{self.process.pid}/status")
        peak = 0
        try:
            for line in info.read_text().splitlines():
                if line.startswith("VmHWM:"):
                    peak = int(line.split()[1])
        except OSError:
            pass
        resources = [getattr(self,"cold",0),peak]
        super().close()


def play(job):
    name,game,training = job
    mode,seed,sid = game
    runner.Worker = TimedWorker
    frames = []
    start = time.perf_counter()
    r,us = runner.episode(task(),source(name),seed,mode,frames)
    duration = time.perf_counter()-start
    check(r.pop("case")==sid and r.pop("seed")==seed,"opening changed")
    if training:
        for f in frames:
            if f[0]:
                f[0] = base64.b64encode(zlib.compress(base64.b64decode(f[0]),6)).decode()
        r["frames"] = frames
    r.update(variant=mode,us=us,cold_us=resources[0],peak_kib=resources[1],seconds=duration,
             actions=[f[1] for f in frames if f[0]])
    return r


def tally(data,mode):
    group = [r for r in data if r["variant"]==mode]
    return [sum(r["status"]=="won" for r in group),sum(r["score"] for r in group)]


def brief(data):
    return {v:tally(data,v) for v in ("stress","standard")}


def summary(data):
    times = sorted(t for r in data for t in r["us"])
    cold = sorted(r["cold_us"] for r in data)
    peaks = [r["peak_kib"] for r in data]
    quant = lambda v,p: v[math.ceil(len(v)*p)-1] if v else 0
    errors = sum(r["status"] not in ("won","lost") or r["mode"]!="seccomp" for r in data)
    return dict(outcome=brief(data),errors=errors,peak_kib=max(peaks),missing_peak=peaks.count(0),
                p50_us=quant(times,.5),p95_us=quant(times,.95),cold50_us=quant(cold,.5),
                cold95_us=quant(cold,.95),seconds=sum(r["seconds"] for r in data),steps=sum(r["steps"] for r in data))


def passes(data):
    v = summary(data)
    return not (v["errors"] or v["missing_peak"]) and v["p95_us"]<=100000 and v["peak_kib"]<=131072


def evaluate(group,names,verify=False):
    draw(None if verify else group)
    for name in dict.fromkeys(names):
        dest = out(group,name)
        tag = group+"-"+name
        if dest.exists() and not verify:
            seal(tag)
            continue
        started = time.time_ns()
        jobs = [(name,game,group=="train") for game in cases(group)]
        with ProcessPoolExecutor(max_workers=16) as pool:
            records = list(pool.map(play,jobs))
        if verify:
            for original,again in zip(rows(group,name),records,strict=True):
                for k in ("steps","mode","variant","status","score","trace","actions","frames"):
                    check(original.get(k)==again.get(k),(name,group,k))
        else:
            obj(dest,dict(time=started,source=sha(source(name)),cases=sha(casefile(group)),records=records))
            seal(tag,[dest])
        if group=="train" or verify:
            print(group,name,summary(records),flush=True)
