"""Sample by frozen first-frame rankings, then measure every opening for audit."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path
import secrets
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from design import (ROOT,T34,IDS,KEYS,POOLS,RECORD,PARENTS,CODES,GROUPS,source,load,sha,obj,keep,
                    locked,require,seal,identity,plans,mapping,ranks)
from trial import (PREV,REVIEW,old_cases,load_task,TASKS,scene,episode,FIELDS,paired_rows)

ARMS = ("uniform","proportional","weighted","naive","top")


def casefile(i,k):
    return ROOT/"cases"/i/(k+".json")


def draw(keys,check=False):
    for i in IDS:
        task = load_task(TASKS/i)
        seeds,seen = old_cases(i,task)
        for d in (PREV,REVIEW,T34):
            for f in (d/"cases"/i).glob("*.json"):
                for seed,sid in load(f)["pairs"]:
                    seeds.add(seed)
                    seen.add(sid)
        for k in KEYS:
            f = casefile(i,k)
            if k not in keys and not f.exists():
                continue
            stress = k=="stress"
            mode = "stress" if stress else "standard"
            n = 300 if stress else 650
            if not f.exists():
                require(not check,"missing "+str(f))
                picks,local,layouts = [],set(),set()
                for _ in range(n*100):
                    seed = secrets.randbits(63)
                    if seed in seeds or seed in local:
                        continue
                    sid = task.make(seed,mode).case_id
                    if sid in seen or sid in layouts:
                        continue
                    local.add(seed)
                    layouts.add(sid)
                    picks.append([seed,sid])
                    if len(picks)==n:
                        break
                require(len(picks)==n,"draw")
                order = [] if stress else secrets.SystemRandom().sample(range(n),n)
                obj(f,dict(time=time.time_ns(),pairs=picks,order=order))
            d = load(f)
            require(len(d["pairs"])==n,"count")
            require(sorted(d["order"])==([] if stress else list(range(n))),"permutation")
            for seed,sid in d["pairs"]:
                require(seed not in seeds and sid not in seen,"overlap")
                require(task.make(seed,mode).case_id==sid,"layout")
                seeds.add(seed)
                seen.add(sid)


@lru_cache(None)
def features(i,k):
    require(k in POOLS,"standard only")
    task = load_task(TASKS/i)
    return [scene(i,task.make(s,"standard").image()) for s,_ in load(casefile(i,k))["pairs"]]


def cells(g):
    j,key = identity(g)
    return load(RECORD/j/"plan.json")[key]["strata"]


def choose(scores,permutation,design):
    n = len(scores)
    require(n==sum(c["size"] for c in design) and sorted(permutation)==list(range(n)),"indices")
    ranking = sorted(range(n),key=scores.__getitem__,reverse=True)
    layers,prop,custom = [],[],[]
    start = 0
    for c in design:
        size = c["size"]
        ids = set(ranking[start:start+size])
        order = [i for i in permutation if i in ids]
        layers.append(sorted(ids))
        prop.append(sorted(order[:size//5]))
        custom.append(sorted(order[:c["take"]]))
        start += size
    return dict(layers=layers,proportional=prop,weighted=custom,
                uniform=[sorted(permutation[:n//5])],top=[sorted(ranking[:n//5])],
                distinct=len(set(scores)))


def selection(job):
    g,k = job
    j,key = identity(g)
    path = RECORD/j/"rank.py"
    x = features(g[0],k)
    # Independent worker chunks keep the CPU cost of a single call bounded.
    scores = [v for a in range(0,len(x),130) for v in ranks(path,key,x[a:a+130])]
    return choose(scores,load(casefile(g[0],k))["order"],cells(g))


def samplefile(g,k):
    return ROOT/"indices"/g/(k+".json")


def samples(keys,check=False):
    jobs = [(g,k) for k in keys if k in POOLS for g in CODES]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for (g,k),data in zip(jobs,pool.map(selection,jobs),strict=True):
            path = samplefile(g,k)
            if not check:
                obj(path,data)
            require(load(path)==data,"selection mismatch "+g+k)


def result(g,k):
    return ROOT/"results"/g/(k+".json")


def rows(g,k):
    data = load(result(g,k))
    f = casefile(g[0],k)
    require(data["cases"]==sha(f) and data["source"]==sha(source(g)),"provenance")
    require(data["fields"]==list(FIELDS),"schema")
    return [dict(seed=seed,case=sid,**dict(zip(FIELDS,r,strict=True)))
            for (seed,sid),r in zip(load(f)["pairs"],data["rows"],strict=True)]


def evaluate(job):
    g,k,verify = job
    f = casefile(g[0],k)
    path = result(g,k)
    if path.exists() and not verify:
        rows(g,k)
        return
    src = source(g)
    task = load_task(TASKS/g[0])
    data = []
    start = time.monotonic()
    for seed,sid in load(f)["pairs"]:
        r,_ = episode(task,src,seed,"stress" if k=="stress" else "standard")
        require(r["case"]==sid,"episode")
        data.append(r)
    if verify:
        for x,y in zip(data,rows(g,k),strict=True):
            x["mode"] = y["mode"]
            require(x==y,"trajectory "+g+k)
    else:
        b = dict(source=sha(src),cases=sha(f),fields=FIELDS,seconds=time.monotonic()-start,
                 rows=[[r[key] for key in FIELDS] for r in data])
        keep(path,(json.dumps(b,separators=(",",":"))+"\n").encode())


def jobs(keys):
    return [(g,k) for k in keys for g in PARENTS+CODES]


def run(keys,verify=False):
    todo = [(g,k,verify) for g,k in jobs(keys)]
    with ProcessPoolExecutor(max_workers=min(16,len(todo))) as pool:
        list(pool.map(evaluate,todo))
    print("verified" if verify else "ran",len(todo),"batches",flush=True)


def feedback(j):
    doc = {}
    k = POOLS[0]
    x = features(j[0],k)
    a = rows(j[0]+"A",k)
    for key,g in mapping(j).items():
        b = rows(g,k)
        paired_rows(a,b)
        v = [[int(s["status"]=="won"),s["score"],int(t["status"]=="won"),t["score"]]
             for s,t in zip(a,b,strict=True)]
        doc[key] = [dict(scenes=[x[n] for n in ix],outcomes=[v[n] for n in ix])
                    for ix in load(samplefile(g,k))["weighted"]]
    return doc


def draws(keys):
    return [casefile(i,k) for i in IDS for k in keys]+[
        samplefile(g,k) for k in keys if k in POOLS for g in CODES]


def results(keys):
    return [result(g,k) for g,k in jobs(keys)]


def stage(work,pilot):
    for j in GROUPS:
        seal("plan"+j,plans(j),True)
        if not pilot:
            seal("decision"+j,[RECORD/j/"verdict.json"],True)
    if pilot:
        seal("sampling",[ROOT/"census.py"])
    else:
        seal("sampling",[ROOT/"census.py"],True)
        seal("analysis",[ROOT/"analyze_strata.py"])
    keys = [POOLS[0]] if pilot else KEYS[1:]
    name = "pilot" if pilot else "final"
    draw(keys)
    samples(keys)
    seal("draw-"+name,draws(keys))
    run(keys)
    seal("done-"+name,results(keys))
    if pilot:
        for j in GROUPS:
            f = RECORD/j/"sample.json"
            obj(f,feedback(j))
            seal("sample"+j,[f])
            keep(work/j/f.name,f.read_bytes())


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("stage",choices=("pilot","final"))
    args = cli.parse_args()
    locked()
    stage(args.work,args.stage=="pilot")
