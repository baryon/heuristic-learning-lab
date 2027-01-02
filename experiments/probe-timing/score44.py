"""Paired T44 score, exact waiting law and a timing-preserving offline comparison."""
from pathlib import Path
from operator import itemgetter
from statistics import mean,median
from fractions import Fraction
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials44 import *


@lru_cache(None)
def draws(n):
    rng = random.Random(4401)
    labels = tuple(range(n))
    return [itemgetter(*rng.choices(labels,k=n)) for i in range(10000)]


def contrast(x,y):
    diff = [a-b for a,b in zip(x,y,strict=True)]
    n = len(diff)
    if max(diff)==min(diff):
        ci = [diff[0],diff[0]]
    else:
        values = sorted(sum(f(diff))/n for f in draws(n))
        ci = [values[249],values[9749]]
    return dict(points=mean(diff),ci=ci,better=sum(d>0 for d in diff),
                lower=sum(d<0 for d in diff),tied=diff.count(0))


def paired(data,a,b):
    x,y = data[a],data[b]
    z = contrast([r["score"] for r in x],[r["score"] for r in y])
    for k in ("harm","correct16","proposal16"):
        z[k+"_added"] = sum(u[k] and not v[k] for u,v in zip(x,y,strict=True))
        z[k+"_removed"] = sum(v[k] and not u[k] for u,v in zip(x,y,strict=True))
    return z


def law(ops,rates):
    survival = Fraction(1)
    weights = []
    for o in ops:
        w = survival*Fraction(*rates[o["wait"]])
        weights.append(w)
        survival -= w
    weights.append(survival)
    require(sum(weights)==1 and min(weights)>=0,"waiting probabilities")
    return weights


def exchange(rows):
    # Pairing each device uniformly with one of the others gives the same
    # expectation as averaging over all complete random pairings.
    policy = []
    for d in rows:
        table = {r["wait"]:r["score"] for r in d["options"]}
        policy.append((table,d["S"]))
    different = feasible = active = gain = active_gain = 0
    n = len(policy)
    for (p,a),(q,b) in itertools.combinations(policy,2):
        if a==b:
            continue
        different += 1
        if b in p and a in q:
            feasible += 1
            delta = p[a]+q[b]-p[b]-q[a]
            gain += delta
            if a is not None and b is not None:
                active += 1
                active_gain += delta
    return dict(pairs=n*(n-1)//2,different=different,feasible=feasible,active=active,
                S_minus_random=gain/(n*(n-1)),per_swappable=gain/(2*feasible) if feasible else None,
                per_active=active_gain/(2*active) if active else None)


def compact(s):
    return {k:s[k] for k in ("score","correct16","proposal16","harm")}


def timing(d,m,records,data,n,coins,rates,branches):
    v = records["V"][n]
    ops = opportunities(v)
    options,choices = [],{}
    for a in ARMS:
        r = records[a][n]
        o = select(ops,a,coins)
        check(d,m,a,r,v,o)
        if a in "TSW":
            choices[a] = o["wait"] if o else None
            if o:
                prev.same_fork(branches[o["t"]],r)
    for o in ops:
        b = branches[o["t"]]
        check(d,m,"W",b,v,o)
        s = prev.grade(d,m,b)
        options.append(dict(**o,**compact(s),error=b["error"]))
    options.append(dict(t=None,wait=None,**compact(data["V"][n]),error=v["error"]))
    weights = law(ops,rates)
    for row,w in zip(options,weights,strict=True):
        row["p"] = float(w)
    expected = {k:float(sum(w*x[k] for x,w in zip(options,weights)))
                for k in ("score","correct16","proposal16","harm")}
    return dict(**choices,options=options,expected=expected,
                best=max(x["score"] for x in options),possible=any(x["correct16"] for x in options))


def distribution(dates,devices,a):
    counts = [0.0]*(LIMIT+1)
    window = 0
    for d,z in zip(devices,dates,strict=True):
        for o in z["options"]:
            wait = o["wait"]
            weight = o["p"] if a=="expected" else int(wait==z[a])
            counts[-1 if wait is None else wait] += weight
            if wait is not None and o["t"]<d["start"]+15:
                window += weight
    used = sum(counts[:-1])
    return dict(counts=counts,used=used,in_window=window,
                delay=sum(i*x for i,x in enumerate(counts[:-1]))/used if used else None)


def evaluate(m,rows,coins,rates):
    records = {a:read(path(m,a)) for a in ARMS}
    data,info = {},{}
    for a in ARMS+"F":
        data[a] = [prev.grade(d,m,records[a][n] if a!="F" else None) for n,d in enumerate(rows)]
        info[a] = prev.describe(data[a])
        if a!="F":
            us = sorted(u for r in records[a] for u in r["us"])
            info[a].update(frames=len(us),p95_us=us[math.ceil(.95*len(us))-1] if us else None,
                           max_us=max(us,default=None),failures=sum(bool(r["error"]) for r in records[a]))
    dates = data["timing"] = []
    for i in range(0,N,CHUNK):
        batch = read(forkfile(m,i))
        keys = [(n,o["t"]) for n,o in jobs_for(rows,records["V"],i)]
        require(keys==[(n,t) for n,t,r in batch],"complete coverage")
        tables = {n:{} for n in range(i,i+CHUNK)}
        for n,t,r in batch:
            tables[n][t] = r
        for n,branches in tables.items():
            dates.append(timing(rows[n],m,records,data,n,coins[n],rates,branches))
    info["alternatives"] = sum(len(z["options"])-1 for z in dates)
    info["branch_errors"] = sum(bool(o["error"]) for z in dates for o in z["options"][:-1])
    info["pairs"] = {p:paired(data,*p) for p in ("ST","SW","SV","SI","WT")}
    info["delays"] = {a:distribution(dates,rows,a) for a in ("T","S","W","expected")}
    info["expected"] = {k:mean(z["expected"][k] for z in dates) for k in dates[0]["expected"]}
    info["S_minus_expected"] = contrast([r["score"] for r in data["S"]],[z["expected"]["score"] for z in dates])
    info["choice_ceiling"] = dict(score=mean(z["best"] for z in dates),correct16=sum(z["possible"] for z in dates))
    if m=="X":
        info["exchange"] = exchange(dates)
        info["types"] = {k:{a:prev.describe([s for d,s in zip(rows,data[a]) if d["kind"]==k])
                            for a in ARMS+"F"} for k in ("echo","notch")}
    return data,info


def score(write=False):
    seal("forks")
    rows,coins,rates = devices(),load(HERE/"coins.json"),calibrate()
    scores,summary = {},{}
    for m in MODES:
        scores[m],z = evaluate(m,rows,coins,rates)
        summary[m] = z
        print(m,z["alternatives"],[(a,round(z[a]["score"],3),z[a]["correct16"],z[a]["proposal16"])
                                   for a in ARMS],flush=True)
    x,b,k = [summary[m] for m in ("X","B","K")]
    primary = x["pairs"]["ST"]["ci"][0]>0
    signal = primary and x["S_minus_expected"]["ci"][0]>0
    replace = (signal and x["S"]["proposal16"]>=x["T"]["proposal16"] and
               all(z["S"]["harm"]<=z["T"]["harm"] for z in (x,b)) and k["S"]["score"]>=k["T"]["score"])
    summary.update(primary=primary,signal=signal,replace=replace)
    for name,values in (("summary",summary),("scores",scores)):
        p = HERE/(name+".json")
        if write:
            obj(p,values)
        require(load(p)==values,name)
    seal("scored",[HERE/"scores.json",HERE/"summary.json"])
    print("S-T",x["pairs"]["ST"],"S-E(W)",x["S_minus_expected"],"replace",replace)


if __name__=="__main__":
    score("--record" in sys.argv)
