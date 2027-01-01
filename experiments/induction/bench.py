"""Frozen paired sampling, isolated RGB execution and deterministic scoring."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
import json
import math
import multiprocessing
import random
import secrets
import sys
import tempfile
import time
import os

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
TASK = ROOT/"task"
SKILLS = REPO/".agents/skills"
GEN = SKILLS/"build-adaptive-rgb"
CORE = SKILLS/"learn-observable-task"
sys.path[:0] = [str(ROOT),str(GEN/"scripts"),str(CORE/"scripts")]
from hand import sha,listing,load
import bundle
import run as runner

J = runner.load_task(TASK)
ARMS = "ABC"
REPS = "12"
MODES = ("stress","standard")
SPLITS = {"train":(80,20),"valid":(80,20),"blind":(300,300),"offline":(10,10)}
NAME = "play-"+J.info["id"]


def require(ok,why):
    if not ok:
        raise ValueError(why)


def keep(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        tmp = p.with_suffix(p.suffix+".part")
        tmp.write_bytes(data)
        tmp.rename(p)
    require(p.read_bytes()==data,p)


def encode(x):
    return (json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n").encode()


def obj(p,d):
    keep(p,encode(d))


def record(tag,files=None):
    p = ROOT/"receipts"/(tag+".json")
    if files is not None:
        hashes = {str(g.relative_to(REPO)):sha(g) for f in files for g in
                  ([f] if f.is_file() else [f/k for k in listing(f)])}
        require(hashes,tag)
        if not p.exists():
            obj(p,dict(time=time.time_ns(),hashes=hashes))
        require(load(p)["hashes"]==hashes,tag)
    d = load(p)
    for k,h in d["hashes"].items():
        require(sha(REPO/k)==h,k)
    return d["time"]


def folder(i):
    return ROOT/("rep"+i)


def casefile(i,g):
    return folder(i)/"cases"/(g+".json")


def cases(i,g):
    return load(casefile(i,g))["cases"]


def retired():
    return set(map(tuple,load(ROOT/"history.json")))


def used_cases():
    calibration = {J.make(seed,"standard").case_id for seed in [*range(20),39]}
    keys = {bytes(t).hex() for t in retired()} | calibration
    used = set()
    for i in REPS:
        for g in SPLITS:
            if not casefile(i,g).exists():
                continue
            record(i+"-"+g+"-draw")
            batch = cases(i,g)
            require([m for m,s,k in batch]==[m for m,n in zip(MODES,SPLITS[g]) for _ in range(n)],"size")
            for m,s,k in batch:
                require(s not in used and k not in keys and J.make(s,m).case_id==k,"overlap")
                used.add(s)
                keys.add(k)
    return keys,used


def draw(i,g):
    record(dict(train="design",valid=i+"-versions",blind="freeze",offline="freeze")[g])
    if casefile(i,g).exists():
        record(i+"-"+g+"-draw")
        return
    keys,used = used_cases()
    out = []
    for m,n in zip(MODES,SPLITS[g]):
        block = n if g=="offline" else 1
        for _ in range(n//block):
            for attempt in range(10000):
                s = secrets.randbelow(2**63-1000)+100
                b = [[m,s+j,J.make(s+j,m).case_id] for j in range(block)]
                if (len(set(row[2] for row in b))==block and
                    all(seed not in used and k not in keys for _,seed,k in b)):
                    break
            else:
                raise ValueError("insufficient new devices")
            keys.update(k for _,_,k in b)
            used.update(seed for _,seed,_ in b)
            out.extend(b)
    obj(casefile(i,g),dict(time=time.time_ns(),cases=out))
    record(i+"-"+g+"-draw",[casefile(i,g)])


def source(i,v):
    return folder(i)/"versions"/v[:2]


def policy(i,v):
    return source(i,v)/"policy.py"


def meta(i,v):
    return load(source(i,v)/"meta.json")


def export(i,v,dest):
    kind = meta(i,v)["route"]
    wd = Path.cwd()
    try:
        os.chdir(REPO)
        from argparse import Namespace
        return bundle.build(Namespace(task=TASK.relative_to(REPO),policy=policy(i,v),
                    expected=sha(policy(i,v)),out=dest,version=v,route=kind,
                    weights=None if kind=="code" else "WEIGHTS",max_parameters=8192,max_bytes=524288))
    finally:
        os.chdir(wd)


def resources(i,v):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)/NAME
        try:
            size = export(i,v,out)
        except (ValueError,SyntaxError) as exc:
            return dict(error=str(exc),package=None)
        return dict(package=size,source=policy(i,v).stat().st_size,weights=load(out/"manifest.json")["weights"])


class Timed(runner.Worker):
    def __init__(self,*args):
        self.start = time.perf_counter_ns()
        super().__init__(*args)

    def receive(self):
        data = super().receive()
        if not hasattr(self,"cold"):
            self.cold = (time.perf_counter_ns()-self.start)//1000
        return data

    def close(self):
        global measurements
        peak = 0
        try:
            for line in Path(f"/proc/{self.process.pid}/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    peak = int(line.split()[1])
        except OSError:
            pass
        measurements = [getattr(self,"cold",0),peak]
        super().close()


class Channel:
    info = J.info

    def __init__(self,v):
        self.v = v

    def make(self,s,m):
        b = self.device = J.make(s,m)
        original = b.step
        def route(answer):
            if len(b.exposed)<9:
                if not isinstance(answer,list) or len(answer)!=3 or type(answer[0])!=int:
                    raise ValueError("format")
                expected = {"B":-1,"C":-2}.get(self.v[0])
                if expected is not None and answer[0]!=expected:
                    raise ValueError("sampling violation")
                if expected is None and (not 0<=answer[0]<49 or answer[0] in b.exposed):
                    raise ValueError("invalid probe")
                # Frozen A estimator, receiving the actual B/C observations instead.
                if len(self.v)>2:
                    answer = [{"B":-1,"C":-2}[self.v[2]],*answer[1:]]
            original(answer)
        b.step = route
        return b


def play(params):
    i,v,(m,s,k) = params
    channel = Channel(v)
    runner.Worker = Timed
    frames = []
    before = time.perf_counter()
    r,us = runner.episode(channel,policy(i,v),s,m,frames)
    elapsed = time.perf_counter()-before
    b = channel.device
    require(r.pop("case")==k and r.pop("seed")==s,"identity")
    r.update(variant=m,us=us,cold=measurements[0],peak=measurements[1],seconds=elapsed,
             visible=[[j,b.table[j]] for j in b.exposed],decisions=[row[1:] for row in frames])
    valid = r["status"] in ("won","lost") and r["mode"]=="seccomp" and len(b.track)==8
    if not valid:
        r.update(ok=False,score=0,exact=False,unseen=0,correct=0,controlled=0,stable=None,
                 contradictory=0,falsified=0)
    else:
        full = [tuple(a[1])==b.table for a in b.track]
        final = b.track[-1]
        right = [y==z for y,z in zip(final[1],b.table)]
        stable = max([n+1 for n,x in enumerate(full) if not x],default=0) if full[-1] else None
        conflicts = sum(pred[1][j]!=b.table[j] for t,pred in enumerate(b.track) for j in b.exposed[:t+2])
        disproved = sum(pred[1][j]!=b.table[j] for pred,j in zip(b.track,b.exposed[2:]))
        r.update(ok=True,exact=full[-1],unseen=sum(ok for j,ok in enumerate(right) if j not in b.exposed),
                 correct=sum(right),controlled=J.hits(b.table,b.goals,final[2]),stable=stable,
                 contradictory=conflicts,falsified=disproved)
    return r


def path(i,g,v):
    return folder(i)/"results"/g/(v+".json")


@lru_cache(96)
def rows(i,g,v):
    return load(path(i,g,v))["rows"]


def quant(numbers):
    seq = sorted(numbers)
    return [seq[math.ceil(p*len(seq))-1] if seq else 0 for p in (.5,.95)]


def summary(data):
    us = [u for r in data for u in r["us"]]
    d = {}
    for m in MODES:
        group = [r for r in data if r["variant"]==m]
        d[m] = dict(n=len(group),exact=sum(r["exact"] for r in group),
            unseen=sum(r["unseen"] for r in group),wins=sum(r["status"]=="won" and r["ok"] for r in group),
            points=sum(r["score"] for r in group),controlled=sum(r["controlled"] for r in group),
            falsified=sum(r["falsified"] for r in group),contradictions=sum(r["contradictory"] for r in group))
    return dict(**d,errors=sum(not r["ok"] for r in data),peak_kib=max(r["peak"] for r in data),
            missing=sum(not r["peak"] for r in data),all_us=quant(us),maximum_us=max(us,default=0),
            first_us=quant(r["us"][0] for r in data if r["us"]),cold_us=quant(r["cold"] for r in data),
            later_us=quant(t for r in data for t in r["us"][1:]),steps=len(us),seconds=sum(r["seconds"] for r in data))


@lru_cache(None)
def stats(i,g,v):
    return summary(rows(i,g,v))


def evaluate(i,g,names,replay=False):
    if not replay:
        draw(i,g)
    games = cases(i,g)
    names = list(dict.fromkeys(names))
    J.population()
    jobs = [(i,v,c) for v in names for c in games]
    with ProcessPoolExecutor(max_workers=12,mp_context=multiprocessing.get_context("fork")) as pool:
        result = pool.map(play,jobs,chunksize=2)
        for v in names:
            data = [next(result) for _ in games]
            if replay:
                for a,b in zip(data,rows(i,g,v),strict=True):
                    require({k:a[k] for k in a if k not in ("us","peak","cold","seconds")}==
                            {k:b[k] for k in b if k not in ("us","peak","cold","seconds")},(i,g,v))
            else:
                p = path(i,g,v)
                obj(p,dict(time=time.time_ns(),policy=sha(policy(i,v)),rows=data))
                record("-".join((i,g,v)),[p])
            report = summary(data)
            print(i,g,v,[(report[m]["exact"],report[m]["unseen"],report[m]["wins"]) for m in MODES],
                  report["errors"],flush=True)
