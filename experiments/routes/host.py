"""Run each distinct source once per paired batch. No verdict from hidden scoring is fed to a worker."""
import base64
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
from pathlib import Path
import resource
import sys
import time
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

Judge = lru_cache(None)(task)


class Timed(runner.Worker):
    def __init__(self,*args):
        self.started = time.perf_counter_ns()
        super().__init__(*args)

    def receive(self):
        result = super().receive()
        if not hasattr(self,"cold"):
            self.cold = (time.perf_counter_ns()-self.started)//1000
        return result

    def close(self):
        global resources
        peak = 0
        try:
            for line in Path(f"/proc/{self.process.pid}/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    peak = int(line.split()[1])
        except OSError:
            pass
        resources = (getattr(self,"cold",0),peak)
        super().close()


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime+time.process_time()


def play(args):
    i,v,game,training = args
    mode,seed,uid = game
    runner.Worker = Timed
    frames = []
    begin = time.perf_counter(),cpu()
    r,us = runner.episode(Judge(i),src(i,v),seed,mode,frames)
    elapsed = time.perf_counter()-begin[0]
    check(uid==r.pop("case") and seed==r.pop("seed"),"case")
    r.update(variant=mode,us=us,cold_us=resources[0],peak_kib=resources[1],
             seconds=elapsed,cpu=cpu()-begin[1],actions=[f[1] for f in frames if f[0]])
    if training:
        for f in frames:
            if f[0]:
                f[0] = base64.b64encode(zlib.compress(base64.b64decode(f[0]))).decode()
        r["frames"] = frames
    return r


def quant(seq):
    seq = sorted(seq)
    return [seq[math.ceil(len(seq)*p)-1] if seq else 0 for p in (.5,.95)]


def summary(rows):
    by = {}
    for mode in MODES:
        group = [r for r in rows if r["variant"]==mode]
        if group:
            by[mode] = [sum(r["status"]=="won" for r in group),sum(r["score"] for r in group)]
    us = [x for r in rows for x in r["us"]]
    peaks = [r["peak_kib"] for r in rows]
    return dict(by=by,errors=sum(r["status"] not in ("won","lost") or r["mode"]!="seccomp" for r in rows),
                peak_kib=max(peaks),missing_peak=peaks.count(0),all_us=quant(us),max_us=max(us,default=0),
                first_us=quant([r["us"][0] for r in rows if r["us"]]),
                later_us=quant([t for r in rows for t in r["us"][1:]]),
                cold_us=quant([r["cold_us"] for r in rows]),steps=len(us),
                cpu=sum(r["cpu"] for r in rows),seconds=sum(r["seconds"] for r in rows))


def qualifies(s):
    return (not s["errors"] and not s["missing_peak"] and s["peak_kib"]<=128*1024 and
            s["max_us"]<=2000000 and s["all_us"][1]<=100000)


def result_path(i,g,v):
    return root(i)/"results"/g/(digest(src(i,v))+".json")


@lru_cache(128)
def records(i,g,v):
    data = load(result_path(i,g,v))
    check(data["hash"]==digest(src(i,v)),v)
    return data["rows"]


def stats(i,g,v):
    return summary(records(i,g,v))


def by_hash(i,names):
    mapping = {}
    for v in names:
        mapping.setdefault(digest(src(i,v)),v)
    return list(mapping.values())


def evaluate(i,g,names,repeat=False):
    if not repeat:
        draw(i,g)
    jobs = []
    versions = by_hash(i,names)
    games = pairs(i,g)
    for v in versions:
        if repeat or not result_path(i,g,v).exists():
            jobs.extend((i,v,c,g=="train") for c in games)
    if not jobs:
        return
    with ProcessPoolExecutor(max_workers=16) as pool:
        output = pool.map(play,jobs,chunksize=2)
        for v in versions:
            path = result_path(i,g,v)
            if not repeat and path.exists():
                continue
            data = [next(output) for _ in games]
            if repeat:
                for a,b in zip(records(i,g,v),data,strict=True):
                    for key in ("variant","mode","steps","status","score","actions","trace","frames"):
                        check(a.get(key)==b.get(key),(i,g,v,key))
            else:
                obj(path,dict(time=time.time_ns(),name=v,hash=digest(src(i,v)),rows=data))
                receipt("-".join((i,g,v)),[path])
            print(i,g,v,summary(data)["by"],"errors",summary(data)["errors"],flush=True)


def feedback(i,v,detailed):
    response = stats(i,"train",v)
    if detailed:
        response["games"] = []
        for row in records(i,"train",v):
            frames = [[base64.b64encode(zlib.decompress(base64.b64decode(f))).decode() if f else None,a,w]
                      for f,a,w in row["frames"]]
            response["games"].append(dict(variant=row["variant"],status=row["status"],score=row["score"],frames=frames))
    return response
