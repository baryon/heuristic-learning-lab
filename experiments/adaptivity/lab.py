"""Freeze inputs, draw unused devices, and commit all open-loop schedules before execution."""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import hashlib
import importlib.util
import itertools
import json
import math
import multiprocessing
import random
import secrets
import sys
import time

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"induction"
REPO = HERE.parents[1]
sys.path.insert(0,str(PREV))
import bench as prior
from bench import J,runner,sha,require,load,keep,obj,encode,MODES
sys.path.insert(0,str(HERE))
INFER = prior.policy("2","A1")
ARMS = "APFR"
SIZES = (2,3,4)
N = 1200
CENTER = tuple(7*x+y for x in (2,3,4) for y in (2,3,4))
spec = importlib.util.spec_from_file_location("frozen",INFER)
frozen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)


def stamp(tag,paths=None):
    f = HERE/"seals"/(tag+".json")
    if paths is not None:
        files = {str(p.relative_to(REPO)):sha(p) for p in paths}
        if not f.exists():
            obj(f,dict(time=time.time_ns(),files=files))
        require(load(f)["files"]==files,tag)
    d = load(f)
    for name,h in d["files"].items():
        require(sha(REPO/name)==h,name)
    return d["time"]


def locked():
    prior.record("design")
    prior.record("freeze")
    require(sha(INFER)==load(PREV/"freeze.json")["2"]["hashes"]["A1"],"estimator")
    src = [HERE/f for f in ("protocol.md","lab.py","trials.py","analyse.py","population.py",
                            "ceiling.cpp","test_lab.py")]
    return src+[INFER,PREV/"bench.py",PREV/"history.json",PREV/"freeze.json",
        PREV/"task"/"judge.py",PREV/"task"/"task.json",
        *(prior.CORE/"scripts"/f for f in ("worker.py","run.py")),
        *(prior.casefile(i,g) for i in prior.REPS for g in prior.SPLITS)]


@lru_cache(None)
def eligible():
    keys,used = prior.used_cases()
    tables = [t for t in J.population() if bytes(t).hex() not in keys]
    require(len(set(tables))==len(tables)==len(J.population())-len(keys),"population")
    return tables,used


def respond(seen):
    # Same order of candidate tables as the frozen worker.
    return frozen.compatible(sorted(seen))


def coverage():
    left = set(range(49))
    out = [24]
    left.remove(24)
    while left:
        def distance(j):
            return min((j//7-k//7)**2+(j%7-k%7)**2 for k in out)
        j = min(left,key=lambda p:(-distance(p),p))
        left.remove(j)
        out.append(j)
    return out


FIXED = coverage()


def commit_points(initial):
    # Only the two measurements. Identical prefixes of the joint vector share a group.
    pool = respond(initial)
    labels = [0]*len(pool)
    available = [j for j in range(49) if j not in dict(initial)]
    probes = []
    distinct = []
    powers = {}
    for _ in range(4):
        best = None
        for j in available:
            buckets = {}
            for old,t in zip(labels,pool):
                key = old*10+t[j]
                buckets[key] = buckets.get(key,0)+1
            product = 1
            for k in buckets.values():
                if k not in powers:
                    powers[k] = k**k
                product *= powers[k]
            rank = (product,-len(buckets),j)
            if best is None or rank<best:
                best = rank
        j = best[-1]
        labels = [prefix*10+t[j] for prefix,t in zip(labels,pool)]
        probes.append(j)
        available.remove(j)
        distinct.append(-best[1])
    return dict(points=probes,classes=distinct,prior=len(pool))


def plan(specimen):
    mode,seed,ident = specimen
    b = J.make(int(seed),mode)
    require(b.case_id==ident,"device")
    initial = [[j,b.table[j]] for j in b.exposed]
    start = time.perf_counter_ns()
    pre = commit_points(initial)
    us = (time.perf_counter_ns()-start)//1000
    p = dict(initial=initial,P=pre["points"],F=[j for j in FIXED if j not in b.exposed][:4],
             R=b.uniform[2:6],classes=pre["classes"],prior=pre["prior"],plan_us=us)
    for a in "PFR":
        require(len(set(b.exposed+p[a]))==6 and all(0<=v<49 for v in p[a]),"plan")
    return p


def pool():
    J.population()
    return ProcessPoolExecutor(max_workers=12,mp_context=multiprocessing.get_context("fork"))


def draw():
    stamp("design")
    dest = HERE/"cases.json"
    if not dest.exists():
        tables,used = eligible()
        keys = {bytes(t).hex() for t in tables}
        used = set(used)
        batch = []
        for m in MODES:
            for _ in range(N):
                while True:
                    s = 100+secrets.randbelow(2**63-100)
                    k = J.make(s,m).case_id
                    if s not in used and k in keys:
                        break
                keys.remove(k)
                used.add(s)
                batch.append([m,str(s),k])
        obj(dest,batch)
    stamp("draw",[dest])


def schedules(check=False):
    stamp("draw")
    games = load(HERE/"cases.json")
    tables,previous = eligible()
    require([m for m,s,k in games]==[m for m in MODES for _ in range(N)],"size")
    seeds = {int(s) for m,s,k in games}
    ids = {k for m,s,k in games}
    require(len(seeds)==len(ids)==N*2 and not seeds&previous and
            ids<={bytes(t).hex() for t in tables},"disjoint devices")
    with pool() as p:
        schedules = list(p.map(plan,games,chunksize=6))
    f = HERE/"plans.json"
    if check:
        for x,y in zip(schedules,load(f),strict=True):
            x.pop("plan_us")
            y.pop("plan_us")
            require(x==y,"plan changed")
    else:
        obj(f,schedules)
    stamp("plans",[f])
    print(len(games),"new devices from",len(tables),"eligible",flush=True)


if __name__=="__main__":
    if sys.argv[1]=="freeze":
        stamp("design",locked())
    elif sys.argv[1]=="plans":
        draw()
        schedules((HERE/"plans.json").exists())
