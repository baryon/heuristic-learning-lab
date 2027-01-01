"""Verify information flow and score paired adaptations, one seed at a time."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial_drift import (ROOT,ROLES,ARMS,N,LENGTH,KINDS,seeds,records,check,
                         read,targeted,target,load,dump,digest,machines)
from factory import TOOLS,HIGH,WIDTH

spec = spec_from_file_location("patrol_score",ROOT.parent/"patrol"/"score.py")
base = module_from_spec(spec)
spec.loader.exec_module(base)


def windows(a,b):
    return dict(first=(0,WIDTH),before=(a-1-WIDTH,a-1),after=(a-1,a-1+WIDTH),
                back=(b-1,b-1+WIDTH),full=(0,LENGTH))


def trace(row,path,arm):
    u,q,y = row["usual"],row["proposal"],row["slots"]
    n = len(u)
    check(n<=len(path) and len(q)==len(y)==12*n and (n<len(path))==bool(row["error"]),"length")
    out = {k:[] for k in ("advice","old","hit","changed","wins","losses","would","test_old","missed")}
    for j,(old,_,fault,rate) in enumerate(path[:n]):
        proposal = q[12*j:12*j+12]
        target(proposal)
        t = proposal if arm=="auto" else targeted(u[j])
        x = target(t)
        answer = y[12*j:12*j+12]
        check(u[j] in TOOLS and answer==read(t,fault),"feedback")
        hit = x==fault
        check(hit==(answer!=read(t,"")),"score")
        would = u[j]==fault
        flags = (u[j]==old,x==old,hit,x!=u[j],hit and not would,would and not hit,
                 would,x!=u[j] and x==old,old==fault and not hit)
        for v,flag in zip(out.values(),flags,strict=True):
            v.append("1" if flag else "0")
    return {k:"".join(v).ljust(len(path),"?") for k,v in out.items()}


def count(t,lo,hi):
    out = {k:v.count("1",lo,hi) for k,v in t.items()}
    out["errors"] = t["hit"].count("?",lo,hi)
    out["n"] = 1
    check(out["hit"]==out["would"]+out["wins"]-out["losses"],"immediate effect")
    return out


def refs(path):
    out = {k:"" for k in ("skip","recheck","informed","faults")}
    for old,_,fault,rate in path:
        other = TOOLS[(int(old)+1)%5]
        for k,x in (("skip",other),("recheck",old),("informed",old if rate==HIGH else other)):
            out[k] += str(int(x==fault))
        out["faults"] += str(int(bool(fault)))
    return out


def adapt(advice,start,up):
    lo = start-1
    want,other = ("1","0") if up else ("0","1")
    before = advice[lo-10:lo]
    prior = before.count(other)>=8
    complete = next((j for j in range(10,WIDTH+1)
                     if advice.count(want,lo+j-10,lo+j)>=8),0)
    return dict(n=1,already=int(before.count(want)>=8),opposite=int(prior),reached=int(bool(complete)),
                delay=complete,reversed=int(prior and bool(complete)),lag=complete if prior else 0)


def prefix(row,n):
    return row["usual"][:n],row["proposal"][:12*n],row["slots"][:12*n]


def forks(rise,low,a):
    check(prefix(rise,a-1)==prefix(low,a-1),"common prefix")
    if rise["error"] or low["error"]:
        return dict(incomplete=1,signal=0,revision=0,signal_delay=0,revision_delay=0)
    x,y = rise["slots"],low["slots"]
    cut = next((j for j in range(a-1,LENGTH) if x[12*j:12*j+12]!=y[12*j:12*j+12]),LENGTH)
    n = min(cut+1,LENGTH)
    check(prefix(rise,n)[:2]==prefix(low,n)[:2],"action before evidence")
    revision = next((j for j in range(n,LENGTH) if rise["usual"][j]!=low["usual"][j]),LENGTH)
    return dict(incomplete=0,signal=int(cut<LENGTH),revision=int(revision<LENGTH),
                signal_delay=cut-a+2 if cut<LENGTH else 0,
                revision_delay=revision-a+2 if revision<LENGTH else 0)


def block(seed,data):
    a,b,paths = machines(seed)
    w = windows(a,b)
    check(len(data)==len(ROLES)*len(ARMS)*len(KINDS),"complete block")
    result = {}
    for k,path in paths.items():
        baseline = refs(path)
        for stage,(lo,hi) in w.items():
            result[f"{k}-refs-{stage}"] = {u:v.count("1",lo,hi) for u,v in baseline.items()}
        for r in ROLES:
            for arm in ARMS:
                key = f"{r}-{k}-{arm}"
                t = trace(data[key],path,arm)
                for stage,(lo,hi) in w.items():
                    result[key+"-"+stage] = count(t,lo,hi)
                result[key+"-up"] = adapt(t["advice"],a,True)
                result[key+"-down"] = adapt(t["advice"],a,False)
                result[key+"-return"] = adapt(t["advice"],b,False)
    for r in ROLES:
        for arm in ARMS:
            p = {k:data[f"{r}-{k}-{arm}"] for k in KINDS}
            result[f"{r}-{arm}-fork"] = forks(p["rise"],p["low"],a)
            check(prefix(p["rise"],b-1)==prefix(p["pulse"],b-1),"pulse")
            check(prefix(p["fall"],a-1)==prefix(p["high"],a-1),"fall")
    return result


def report():
    blocks = [block(seed,d) for seed,d in zip(seeds(),records(),strict=True)]
    totals = {k:base.total([b[k] for b in blocks]) for k in blocks[0]}
    main = {}
    for r in ROLES:
        d = [b[f"{r}-rise-auto-after"]["hit"]-b[f"{r}-rise-usual-after"]["hit"] for b in blocks]
        main[r] = base.interval(d,2701)
    return dict(n=N,main=main,totals=totals)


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
    result = report()
    if create:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
    print(result["main"])
