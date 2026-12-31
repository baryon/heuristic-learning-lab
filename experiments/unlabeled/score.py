"""Reconstruct T15 contrasts without executing the submitted programs."""
import argparse
import csv
import gzip
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import ROOT, ROLES, check, seeds, digest, load, dump
from world import KNOWN, HIDDEN, KINDS, N, ORDERS, observe, sample
from run import MODES, FIELDS, path, valid


def verify(i,k,m,row,tape,slots,random_test,active,orders,truth):
    check((int(row["i"]),row["kind"],row["mode"])==(i,k,m),"order")
    check(row["tape"]==tape and row["slots"]==slots,"log")
    t,a = row["test"],row["answers"]
    ok = row["status"]=="ok"
    if m=="random":
        check(t==random_test,"random")
    elif m=="logs":
        check(t=="","empty")
    else:
        check(t==active and (not ok or valid(t,8)),"chosen tape")
    check(observe(t,k)==a,"answers")
    y = row["predictions"]
    check(valid(y,ORDERS*12 if ok else 0) and row["novel"] in ("0","1"),"response")
    fits = [observe(tape,kind)+observe(t,kind) for kind in KNOWN]
    refuted = slots+a not in fits
    alarm = row["novel"]=="1"
    if m=="bank" and ok:
        matches = [sum(x==w for x,w in zip(p,slots+a,strict=True)) for p in fits]
        best = KNOWN[matches.index(max(matches))]
        check(alarm==refuted and y=="".join(observe(o,best) for o in orders),"T14 selection")
    hits = sum(x==w for x,w in zip(y,truth))
    full = sum(y[j:j+12]==truth[j:j+12] for j in range(0,len(y),12))
    return dict(correct=full,hits=hits,novel=int(alarm and ok),refuted=int(refuted),
                silence=int(refuted and not alarm and ok),early=int(alarm and not refuted and ok),
                perfect=int(full==ORDERS),errors=int(not ok))


def decode(role,items):
    out = {k:{m:[] for m in MODES} for k in KINDS}
    actions = {}
    with gzip.open(path(role),"rt",newline="") as f:
        rows = csv.DictReader(f)
        check(tuple(rows.fieldnames)==FIELDS,"csv header")
        for i,seed in enumerate(items):
            tape,rnd,orders = sample(seed)
            for k in KINDS:
                slots = observe(tape,k)
                truth = "".join(observe(o,k) for o in orders)
                for m in MODES:
                    row = next(rows)
                    if m=="active":
                        active = row["test"]
                        check(actions.setdefault((tape,slots),active)==active,"same log, different choice")
                    rec = verify(i,k,m,row,tape,slots,rnd,active,orders,truth)
                    out[k][m].append(rec)
        check(next(rows,None) is None,"extra rows")
    return out


def paired(d):
    rng = random.Random(1515)
    means = sorted(sum(rng.choices(d,k=N))/N for _ in range(10000))
    return dict(mean=statistics.mean(d),ci95=[means[249],means[9749]])


def summarize(g):
    def agg(kinds,m):
        group = [x for k in kinds for x in g[k][m]]
        return dict(n=len(group),**{key:sum(v[key] for v in group) for key in group[0]})
    result = {"by_kind":{k:{m:agg([k],m) for m in MODES} for k in KINDS}}
    for name,kinds in (("hidden",HIDDEN),("known",KNOWN)):
        scores = {m:agg(kinds,m) for m in MODES}
        effects = {}
        for m in MODES[1:]:
            d = [sum(g[k]["active"][i]["correct"]-g[k][m][i]["correct"] for k in kinds)
                 for i in range(N)]
            effects[m] = paired([x*100/(len(kinds)*ORDERS) for x in d])
        result[name] = dict(scores=scores,active_minus=effects)
    return result


def score():
    items = seeds()
    return {role:summarize(decode(role,items)) for role in ROLES}


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    archive,summary = ROOT/"archive.json",ROOT/"summary.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    data = score()
    if args.seal:
        dump(summary,data)
        dump(archive,manifest())
    check(load(summary)==data,"summary")
    for r,v in data.items():
        for band in ("hidden","known"):
            print(r,band,v[band]["active_minus"])
