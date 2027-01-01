"""Audit the three sample partitions and compare policies on paired streams."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from discovery import (ROOT,PRIOR,R,ROLES,N,KINDS,LOW,HIGH,WIDTH,LENGTH,
                       check,machines,records,seeds,digest,dump,load,deliver,target,read)

spec = spec_from_file_location("badges_score",PRIOR/"score.py")
badges = module_from_spec(spec)
spec.loader.exec_module(badges)
drift = badges.drift
base = badges.base


def windows(point):
    return {"first":(0,WIDTH),**badges.windows(point)}


def versions(k):
    return ("old","new","usual") if k in ("same","different") else ("old","new")


def block(seed,row):
    points,paths = machines(seed)
    n = points["same"]-1
    check(len(row)==len(ROLES)*sum(len(versions(k)) for k in KINDS),"size")
    physical = [(o,f,h) for o,m,f,h in paths["same"]]
    for k,path in paths.items():
        if k!="rise":
            check([(o,f,h) for o,m,f,h in path]==physical,"identity")
    check(paths["same"][:n]==paths["reverse"][:n],"path prefix")
    for r in ROLES:
        for v in ("old","new"):
            check(drift.prefix(row[f"{r}-same-{v}"],n)==drift.prefix(row[f"{r}-reverse-{v}"],n),"prefix")
    scores = {}
    for k,path in paths.items():
        w = windows(points[k])
        refs = drift.refs(path)
        for stage,(lo,hi) in w.items():
            scores[f"{k}-refs-{stage}"] = {j:v.count("1",lo,hi) for j,v in refs.items()}
        for r in ROLES:
            for version in versions(k):
                key = f"{r}-{k}-{version}"
                t = drift.trace(row[key],path,"usual" if version=="usual" else "auto")
                for stage,(lo,hi) in w.items():
                    d = badges.summary(t,path,lo,hi)
                    # Only mixed windows have a well-defined two-group criterion.
                    applicable = bool(d["high_n"] and d["low_n"])
                    scores[key+"-"+stage] = dict(hit=d["hit"],n=1,mixed=int(applicable),
                        both=d["both"],high_n=d["high_n"],high_ok=d["high_correct"],
                        low_n=d["low_n"],low_ok=d["low_correct"],
                        checks_old=d["high_old"]+d["low_old"],errors=d["high_errors"]+d["low_errors"])
                if k=="different":
                    scores[key+"-access"] = access(t,path)
    return scores


def access(t,path):
    """Exploratory check of exposure to counterevidence after failed transfer."""
    at = [i for i in range(1,len(path)) if path[i][1]!=path[i-1][1]]
    check(all(path[i][3]==HIGH for i in at),"different")
    tested = [i for i in at if t["old"][i]=="1"]
    active = [i for i in tested if t["test_old"][i]=="1"]
    return dict(n=1,opportunities=len(at),tested=len(tested),never=int(not tested),
                first_override=int(bool(tested) and tested[0] in active),overrides=len(active),
                new_evidence=sum(t["hit"][i]=="1" for i in active))


def visible_counts():
    # Count only outcomes actually visible to that author. No untested labels.
    out = {}
    for r in ROLES:
        for stage in ("logs","test"):
            evidence = load(R/r/(stage+".json"))
            series = evidence if stage=="logs" else [evidence]
            counts = {}
            for items in series:
                for j,row in enumerate(items):
                    old,mark = row[:2]
                    tape,y = row[-2:]
                    x = target(tape)
                    relation = ("first" if j==0 else "equal" if items[j-1][1]==mark else "changed")
                    k = relation+("-old" if old==x else "-other")
                    z = counts.setdefault(k,dict(n=0,hits=0))
                    z["n"] += 1
                    z["hits"] += y!=read(tape,"")
            out[r+"-"+stage] = counts
    return out


def confirmation(r):
    """Audit both prewritten rules against the observed 159 eligible checks."""
    rows = load(R/r/"test.json")
    groups = {}
    for i,(o,m,tape,y) in enumerate(rows[1:],1):
        pair = rows[i-1][1]+m
        which = "old" if o==target(tape) else "other"
        z = groups.setdefault(pair+"-"+which,dict(n=0,hits=0))
        z["n"] += 1
        z["hits"] += y!=read(tape,"")
    def cell(keys,which):
        items = [groups.get(k+"-"+which,dict(n=0,hits=0)) for k in keys]
        n = sum(z["n"] for z in items)
        return n,sum(z["hits"] for z in items)/n if n else 0
    cells = [cell(p,w) for p in (("AA","BB"),("AB","BA")) for w in ("old","other")]
    a,u,b,v = [x[1] for x in cells]
    details = [cell([k],"old") for k in ("AA","BB","AB","BA")]
    aa,bb,ab,ba = [x[1] for x in details]
    size = min(x[0] for x in cells)>=25 and min(x[0] for x in details)>=(10 if r=="B" else 8)
    direction = (aa>ba and bb>ab) if r=="B" else (aa>b and bb>b)
    benefits = (a-u>=.10 and v>b) if r=="B" else (a-u>=.12 and v-b>=.03)
    return dict(groups=groups,adequate=size,direction=direction,delta=a-b,
                same_gain=a-u,different_gain=v-b,passed=size and direction and a-b>=.20 and benefits)


def report():
    deliver(0)
    deliver(1)
    blocks = [block(s,v) for s,v in zip(seeds(2),records(),strict=True)]
    totals = {k:base.total([b[k] for b in blocks]) for k in blocks[0]}
    pairs = {}
    for r in ROLES:
        for k in KINDS:
            for ref in versions(k):
                if ref=="new":
                    continue
                d = [b[f"{r}-{k}-new-full"]["hit"]-b[f"{r}-{k}-{ref}-full"]["hit"] for b in blocks]
                pairs[f"{r}-{k}-{ref}"] = base.interval(d,2901)
    return dict(n=N,main={r:pairs[r+"-same-old"] for r in ROLES},pairs=pairs,
                visible=visible_counts(),confirm={r:confirmation(r) for r in ROLES},totals=totals)


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    archive,summary_file = ROOT/"archive.json",ROOT/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(archive)==manifest(),"archive")
    result = report()
    if create:
        dump(summary_file,result)
        dump(archive,manifest())
    check(load(summary_file)==result,"summary")
    print(result["main"])
