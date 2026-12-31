"""Independent scoring of sealed T5 schedules and counterfactual output."""
import argparse
import csv
import random
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import ROOT, REC, RUNTIME, ROLES, check, digest, dump, load, locked, path, world


def trial(row,stream,first,end,kind):
    q = {}
    for item in row["probes"].split():
        t, result = item.split(":")
        t = int(t)
        check(t not in q and 1<=t<=96 and len(result)==5 and set(result)<=set("0123"),"bad probe")
        x = tuple(map(int,result[:4]))
        check(world.outlet(x,stream[t-1][3])==int(result[4]),"probe mismatch")
        q[t] = result
    check(len(q)<=4 and sorted(q)==list(q),"invalid schedule")
    moves = row["moves"]
    check(len(moves)<=96 and set(moves)<=set("0123"),"invalid moves")
    errors = int(row["status"]!="ok")
    check(errors or len(moves)==96,"missing step")
    requests = [int(t) for t in row["requests"].split()]
    alarms = [int(t) for t in row["alarms"].split()]
    for annotation in (requests,alarms):
        check(annotation==sorted(set(annotation)) and all(1<=t<=96 for t in annotation),"bad annotation")
    if not errors:
        if row["mode"]=="auto":
            check(list(q)==requests,"requests changed")
        if row["mode"] in ("fixed","none"):
            check(list(q)==([32,64] if row["mode"]=="fixed" else []),"wrong baseline")
    stop = (end if kind=="return" else 97)
    valid = kind!="stable"
    during = [t for t in q if valid and first<=t<stop]
    alarm = alarms[0] if alarms else 0
    if not valid:
        status = "false" if alarm else "quiet"
    elif not alarm:
        status = "miss"
    else:
        status = "early" if alarm<first else "late" if alarm>=stop else "hit"
    hits = [int(a==str(y)) for a,(_,y,_,_) in zip(moves.ljust(96),stream,strict=True)]
    won = [v if t not in q else 0 for t,v in enumerate(hits,1)]
    clean = sum(t not in q and a==str(world.outlet(x,state))
                for t,(a,(x,y,seen,state)) in enumerate(zip(moves.ljust(96),stream,strict=True),1))
    return dict(q=q,errors=errors, first=first, stop=stop, valid=valid, during=len(during),
                before=sum(t<first for t in q) if valid else 0, hits=hits, won=won,
                score=sum(won), clean=clean, forgone=sum(hits)-sum(won),
                status=status, delay=alarm-first+1 if status=="hit" else None,
                wait=during[0]-first+1 if during else None)


def read_group(tag,kind,dense,seeds):
    with path(tag,kind,dense).open(newline="") as f:
        data = list(csv.DictReader(f))
    check(len(data)==len(seeds)*4,"wrong size")
    output = {m:[] for m in world.MODES}
    for i,seed in enumerate(seeds):
        first,end,_ = world.source(seed)
        stream = list(world.inputs(seed,kind,dense))
        for j,mode in enumerate(world.MODES):
            row = data[i//2*8+j*2+i%2]
            check((int(row["pair"]),int(row["side"]),row["mode"])==(i//2,i%2,mode),"row order")
            output[mode].append(trial(row,stream,first,end,kind))
    for i,row in enumerate(output["yoked"]):
        if not row["errors"]:
            check(list(row["q"])==list(output["auto"][i^1]["q"]),"times not swapped")
    return output


def avg(items):
    return round(mean(items),7)


def delays(rows,key):
    values = [r[key] for r in rows if r[key] is not None]
    return {"count":len(values),"median":median(values) if values else None}


def metrics(rows):
    q = sum(len(r["q"]) for r in rows)
    return dict(n=len(rows),errors=sum(r["errors"] for r in rows),
                score=avg(r["score"] for r in rows),points=sum(r["score"] for r in rows),
                clean=avg(r["clean"] for r in rows),
                queries=q,per_run=round(q/len(rows),7),
                zero=sum(not r["q"] for r in rows),
                before=sum(r["before"] for r in rows),during=sum(r["during"] for r in rows),
                alarm=dict(Counter(r["status"] for r in rows)),
                alarm_delay=delays(rows,"delay"),query_delay=delays(rows,"wait"),
                forgone=sum(r["forgone"] for r in rows))


def compare(scenarios, other):
    deltas = [0]*world.PAIRS
    n = 0
    for scene in scenarios:
        for i,(a,b) in enumerate(zip(scene["auto"],scene[other],strict=True)):
            deltas[i//2] += a["score"] - b["score"]
            n+=1
    rng = random.Random(5105)
    draws = sorted(sum(rng.choices(deltas,k=world.PAIRS))/n for _ in range(10000))
    return dict(total=sum(deltas),delta=round(sum(deltas)/n,7),
                ci95=[round(draws[i],7) for i in (249,9749)])


def costs(scenarios):
    replacement = 0
    saved = 0
    lost = 0
    for scene in scenarios:
        for a,b in zip(scene["auto"],scene["none"],strict=True):
            for t,(u,v) in enumerate(zip(a["won"],b["won"],strict=True),1):
                if t in a["q"]:
                    replacement+=v
                else:
                    saved+=int(u>v)
                    lost+=int(u<v)
    return dict(none_wins_on_query_steps=replacement,other_gain=saved,other_loss=lost,
                net=saved-lost-replacement)


def summarize():
    table = {}
    seeds = locked()
    for role in ROLES:
        for dense in (True, False):
            name = role+("_full" if dense else "_sparse")
            data = {k:read_group(role,k,dense,seeds) for k in world.KINDS}
            results = {}
            for kind,runs in data.items():
                results[kind] = {m:metrics(rows) for m,rows in runs.items()}
            pooled = {m:metrics([r for d in data.values() for r in d[m]]) for m in world.MODES}
            comparisons = {m:compare(data.values(),m) for m in ("yoked","none","fixed")}
            breakdown = costs(data.values())
            check(breakdown["net"]==comparisons["none"]["total"],"cost decomposition")
            table[name] = dict(conditions=results,overall=pooled,
                               comparisons=comparisons, costs=breakdown)
    return table


def files():
    paths = [p for p in ROOT.rglob("*") if p.is_file() and p.name!="archive.json"
             and "__pycache__" not in p.parts]
    return {str(p.relative_to(ROOT.parents[1])):digest(p) for p in sorted(paths+[RUNTIME])}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true")
    args=parser.parse_args()
    archive = ROOT/"archive.json"
    if not args.seal:
        check(load(archive)==files(),"archive differs")
    result = summarize()
    if args.seal:
        dump(ROOT/"summary.json",result)
        dump(archive,files())
    check(load(ROOT/"summary.json")==result,"summary changed")
    for k,r in result.items():
        print(k,"auto",r["overall"]["auto"]["score"],"vs.",r["comparisons"])
    print("streams",sum(s["n"] for r in result.values() for s in r["overall"].values()),
          "errors",sum(s["errors"] for r in result.values() for s in r["overall"].values()))
