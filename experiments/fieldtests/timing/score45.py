"""Paired T45 score, exact waiting law and a timing-preserving offline comparison."""
from pathlib import Path
from operator import itemgetter
from statistics import mean,median
from fractions import Fraction
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials45 import *


from score44 import paired,contrast,law


def compact(s):
    return {k:s[k] for k in ("score","correct16","proposal16","harm")}


def timing(d,m,records,data,n,coins,rates,branches):
    v = records["V"][n]
    ops = opportunities(v)
    options,choices = [],{}
    for a in ARMS:
        r = records[a][n]
        o = select(ops,a,coins,v,d)
        check(d,m,a,r,v,o)
        if a in "TSPWO":
            choices[a] = o["wait"] if o else None
            if o:
                prev.same_fork(branches[o["t"]],r)
    for o in ops:
        b = branches[o["t"]]
        check(d,m,"W",b,v,o)
        s = prev.grade(d,m,b)
        options.append(dict(**o,**compact(s),error=b["error"]))
    options.append(dict(t=None,wait=None,**compact(data["V"][n]),error=v["error"]))
    means={}
    for name,field in (("expected","probabilities"),("original","original")):
        weights=law(ops,rates[field])
        for row,w in zip(options,weights,strict=True):
            row[name]=float(w)
        means[name]={k:float(sum(w*x[k] for x,w in zip(options,weights)))
                     for k in ("score","correct16","proposal16","harm")}
    return dict(**choices,options=options,**means)


def distribution(dates,devices,a):
    counts = [0.0]*(LIMIT+1)
    window = 0
    for d,z in zip(devices,dates,strict=True):
        for o in z["options"]:
            wait = o["wait"]
            weight = o[a] if a in ("expected","original") else int(wait==z[a])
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
            terminal=[]
            rollback=[]
            for d,r in zip(rows,records[a]):
                seq=r["actions"]
                truth=W.truth(d,m,28)
                hits=t42.previous.J.hits(truth,d["goals"],seq[28][0][2]) if len(seq)==29 else 0
                terminal.append(hits)
                last=None
                for t,(act,reason) in enumerate(seq):
                    if act[9]=="validated": last=t
                    if act[9]=="revoke" and last is not None:
                        rollback.append(t-last)
                        last=None
            info[a].update(terminal=sum(x>=6 for x in terminal),terminal_hits=mean(terminal),
                           rollback_count=len(rollback),rollback_median=median(rollback) if rollback else None,
                           cold_us=mean(r["cold"] for r in records[a]))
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
    info["pairs"] = {p:paired(data,*p) for p in ("PT","PW","PS","PO","PV","PI","ST","OT")}
    info["delays"] = {a:distribution(dates,rows,a) for a in ("T","P","S","W","O","expected","original")}
    for name in ("expected","original"):
        info[name]={k:mean(z[name][k] for z in dates) for k in dates[0][name]}
        info["P_minus_"+name]=contrast([r["score"] for r in data["P"]],[z[name]["score"] for z in dates])
    info["no_offer"]=sum(len(z["options"])==1 for z in dates)
    if m=="X":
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
    primary = x["pairs"]["PT"]["ci"][0]>0
    signal = primary and x["P_minus_expected"]["ci"][0]>0
    replace = (signal and x["P"]["proposal16"]>=x["T"]["proposal16"] and
               all(z["P"]["harm"]<=z["T"]["harm"] for z in (x,b)) and k["P"]["score"]>=k["T"]["score"])
    summary.update(primary=primary,signal=signal,replace=replace)
    for name,values in (("summary",summary),("scores",scores)):
        p = HERE/(name+".json")
        if write:
            obj(p,values)
        require(load(p)==values,name)
    seal("scored",[HERE/"scores.json",HERE/"summary.json"])
    print("P-T",x["pairs"]["PT"],"P-E(W)",x["P_minus_expected"],"replace",replace)


if __name__=="__main__":
    score("--record" in sys.argv)
