"""Replay T20 inference and compare orders and identification on matched devices."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import start,package,scoring,requests
from audit import advance,inspect
from world import (read,classes,possible,equivalent,MAIN,FAMILY,HORIZONS,BUDGETS,LIMITS,
                   DEVICES,N,ORDERS)
from seal import R,ROOT,ROLES,check,load,dump,digest


def histories():
    active,tries,stamp = start()
    logs = {k:[] for k in active}
    j = 0
    while active:
        stage,stamp = package(f"plan{j}",None,stamp)
        check(list(stage)==list(active),j)
        unique = {}
        for k,q in requests(active).items():
            d = stage[k]
            check(d==unique.setdefault(q,d),"identical inputs")
            logs[k].append({**d,**inspect(active[k],d)})
        replies,active = advance(active,stage)
        _,stamp = package(f"reply{j}",replies,stamp)
        for k,y in replies.items():
            logs[k][-1]["answer"] = y
        j += 1
    return logs,scoring(stamp),tries


def fixed(live,c,h):
    t = "00001110"
    return int(len(classes([k for k in live if read(t,k)==read(t,c)],h))==1)


def bits(orders):
    # One bit per order. Equivalence of all longer caps has already been checked.
    flags = {}
    for h,groups in orders.items():
        for name,ts in groups.items():
            check(len(ts)==(ORDERS if name=="random" else 20) and all(len(t)==h for t in ts),name)
            truth = {c:[read(t,c) for t in ts] for c in FAMILY}
            for c in DEVICES:
                for m in FAMILY:
                    flags[h,name,c,m] = sum(1<<j for j,(a,b) in
                                            enumerate(zip(truth[c],truth[m],strict=True)) if a==b)
    return flags


def metrics(log,control,c,h,orders,flags):
    first,last = log[0],log[-1]
    tests = [d["test"] for d in log if d["test"]]
    out = dict(n=1,initial=first["identified"],fixed=fixed(first["live"],c,h),
               possible=int(first["solvable"]),identified=last["identified"],
               confirmed=int(not last["bad_claim"] and last["identified"]),
               uncertain=int(not last["bad_claim"] and not last["identified"]),
               false_sure=last["false_sure"],claims=len(log),calls=len(tests),
               extended=int(any(len(t)>8 for t in tests)),first_long=int(len(first["test"])>8),
               cost=sum(map(len,tests)),idle=int(not tests),
               short_ok=int(first["can8"]),missed=int(first["solvable"] and not last["identified"]))
    for k in ("error","bad_primary","wrong_short","bad_claim","unnecessary","uninformative"):
        out[k] = sum(d[k] for d in log)
    out["false_sure_all"] = sum(d["false_sure"] for d in log)
    out["gained"] = int(last["identified"] and not control["identified"])
    out["lost"] = int(control["identified"] and not last["identified"])
    out["lucky"] = int(not last["identified"] and last["primary"] is not None
                       and equivalent(c,h)==equivalent(last["primary"],h))
    for name,ts in orders[h].items():
        def hits(d):
            a = d["primary"]
            return 0 if a is None else flags[h,name,c,equivalent(a,12)]
        own,base,prior = hits(last),hits(control),hits(first)
        for key,val in dict(n=len(ts),correct=own.bit_count(),prior=prior.bit_count(),
                            wins=(own&~base).bit_count(),losses=(base&~own).bit_count(),
                            repaired=(own&~prior).bit_count(),broken=(prior&~own).bit_count()).items():
            out[name+"_"+key] = val
    return out


def aggregate(rows):
    return {k:sum(d[k] for d in rows) for k in rows[0]}


def report():
    logs,orders,tries = histories()
    flags = bits(orders)
    info = {}
    for r in ROLES:
        for h in HORIZONS:
            for b in BUDGETS:
                for m in LIMITS:
                    data = {}
                    for c in DEVICES:
                        rows = []
                        for i in range(N):
                            key = f"{r}-{i}-{c}-{h}-{b}-"
                            rows.append(metrics(logs[key+str(m)],logs[key+"8"][-1],c,h,orders,flags))
                        data[str(c)] = aggregate(rows)
                    data["main"] = aggregate([data[str(c)] for c in MAIN])
                    info[f"{r}-{h}-{b}-{m}"] = data
    return dict(tries=tries,results=info),logs



def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    archive,summary = ROOT/"archive.json",ROOT/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(archive)==manifest(),"archive")
    result,_ = report()
    if create:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
    for r in ROLES:
        for m in LIMITS:
            v = result["results"][f"{r}-12-16-{m}"]["main"]
            print(r,m,"identified",v["identified"],"unresolved",v["uncertain"],
                  "fixed",v["fixed"],"cost",v["cost"],"errors",v["error"],
                  "uniform",v["random_correct"],"directed",sum(v[k+"_correct"] for k in "345"))
