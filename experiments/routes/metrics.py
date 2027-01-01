"""Primary endpoint is defined before the first author sees baseline feedback."""
from functools import lru_cache
from pathlib import Path
import random
import statistics
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from develop import *


@lru_cache(None)
def interval(delta):
    n = len(delta)
    assert n==300
    if len(set(delta))==1:
        return [100*delta[0]]*2
    rng = random.Random(3601)
    boot = sorted(sum(rng.choices(delta,k=n)) for _ in range(10000))
    return [100*boot[x]/n for x in (249,9749)]


def compare(i,v,w):
    out = {}
    for mode in MODES:
        a,b = [[r for r in records(i,"blind",k) if r["variant"]==mode] for k in (v,w)]
        pairs_ = list(zip(a,b,strict=True))
        delta = tuple(int(x["status"]=="won")-int(y["status"]=="won") for x,y in pairs_)
        points = [x["score"]-y["score"] for x,y in pairs_]
        out[mode] = dict(n=len(delta),gains=delta.count(1),losses=delta.count(-1),net=sum(delta),
                         pp=sum(delta)*100/len(delta),interval=interval(delta),points=sum(points),
                         unchanged_points=sum(p for p,d in zip(points,delta) if d==0),
                         changed=sum(x["actions"]!=y["actions"] for x,y in pairs_))
    return dict(plus=v,minus=w,**out)


def gate(i,v):
    if v==BASE:
        return BASE
    m = compare(i,v,BASE)
    if (not qualifies(stats(i,"blind",v)) or not load(handin(i,v))["compliant"] or
        m["stress"]["net"]<=0 or m["standard"]["net"] < -9):
        return BASE
    return v


def budget(i,v):
    m = meta(i,v)
    h = load(handin(i,v))
    previous = load(handin(i,v[0]+str(int(v[1])-1))) if int(v[1])>1 else {}
    return dict(route=m["route"],sim=m["sim_steps"],visits=m["visits"],cpu=m["cpu_seconds"],
                seconds=h["stage_s"]-previous.get("stage_s",0),weights=h["weights"],
                source=src(i,v).stat().st_size,package=package_size(i,v))


def phases(i):
    d = {"train":[BASE,"A0","C0"]}
    for n in range(1,4):
        arms = active(i,n)
        if arms:
            new = [a+str(n) for a in arms]
            d["train"].extend(new)
            d["check"+str(n)] = new+[parent_at(i,a,n-1) for a in arms]
    d["valid"] = combine(shortlist(i))
    d["blind"] = list(selection(i)["blind"])
    return d


def run_result(i):
    s = selection(i)
    best = s["best"]
    contrasts = {"A-C":(best["A"],best["C"]),"A-R":(best["A"],best["R"])}
    paths = {}
    for a in ARMS:
        contrasts[a+"-first"] = best[a],initial(a)
        contrasts[a+"-base"] = best[a],BASE
        contrasts[a+"0-base"] = initial(a),BASE
        paths[a] = [initial(a)]+[a+str(k) for k in range(1,last(i,a)+1)]
    for v,x in s["ablations"].items():
        contrasts[v+"-ablation"] = v,x
    groups = phases(i)
    return dict(**s,paths=paths,gate={a:gate(i,v) for a,v in best.items()},
                resources={v:budget(i,v) for v in groups["train"] if v!=BASE},
                outcomes={g:{v:stats(i,g,v) for v in versions} for g,versions in groups.items()},
                comparisons={name:compare(i,v,w) for name,(v,w) in contrasts.items()})


def aggregate(studies,contrast,mode):
    values = {i:d["comparisons"][contrast][mode]["pp"] for i,d in studies.items()}
    missing = [i for i in IDS if i not in values]
    if missing:
        return dict(missing=missing,values=values)
    means = {t:statistics.mean(values[t+n] for n in "12") for t in "SIP"}
    omit = {t:statistics.mean(means[u] for u in means if u!=t) for t in means}
    return dict(values=values,tasks=means,mean=statistics.mean(means.values()),
                omit=omit,span=[min(omit.values()),max(omit.values())])


def result():
    studies,errors = {},{}
    for i in IDS:
        try:
            studies[i] = run_result(i)
        except (FileNotFoundError,ValueError) as exc:
            errors[i] = str(exc)
    totals = []
    for i in studies:
        for g,names in phases(i).items():
            for v in by_hash(i,names):
                totals.append(stats(i,g,v))
    return dict(studies=studies,errors=errors,episodes=sum(len(pairs(i,g))*len(by_hash(i,vs))
                for i in studies for g,vs in phases(i).items()),
                totals={k:sum(s[k] for s in totals) for k in ("errors","steps","cpu","seconds")},
                aggregate={label:{mode:aggregate(studies,label,mode) for mode in MODES}
                           for label in ("A-C","A-R","A-first","R-first","C-first","A-base","R-base","C-base")})


if __name__=="__main__":
    data = result()
    print(data["errors"],data["aggregate"]["A-C"])
    obj(ROOT/"summary.json",data)
