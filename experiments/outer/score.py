"""Compute T4's paired, per-stream metrics. Standard library only."""
import argparse
import random
import sys
from pathlib import Path
from statistics import mean, median
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ROOT, REC, LABS, answer, check, check_start, digest, dump,
                    get_cohort, load, manifest, read, world)
from run import SOURCES, PILOT, pilot_log

STABLE, CHANGED = world.KINDS[:2], world.KINDS[2:]


def rate(values):
    return round(mean(values),8) if values else None


def first_alarm(flags):
    return flags.index("1")+1 if "1" in flags else None


def classify(flags, kind, t):
    alarm = first_alarm(flags)
    if kind in STABLE:
        return ("false" if alarm else "quiet"), None
    if not alarm:
        return "miss", None
    if alarm < t:
        return "early", None
    return "detected", alarm-t+1


def audit_development(role):
    pilot = get_cohort("pilot")
    actual = {uid for uid, (_,kind,_,_) in pilot.items() if kind in CHANGED}
    result = {}
    path = lambda name: REC / f"{role}-{name}"
    stamp = load(REC/"start.json")["created"]
    for i in range(1,5):
        submission = load(path(f"stage{i}.json"))
        check(stamp < submission["time"],"out-of-order submission")
        stamp = submission["time"]
        for p,h in submission["files"].items():
            check(digest(ROOT/p)==h,p)
        for p,h in submission["inputs"].items():
            check(digest(path(p))==h,p)
        if i in (2,4):
            lock = load(REC/("pilot.json" if i==2 else "test.json"))
            check(stamp <= lock["freeze"] <= lock["draw"], "premature evaluation")
            stamp = lock["draw"]
            for p,h in lock["files"].items():
                check(digest(ROOT/p)==h,p)
    for n in (1,2):
        plan = load(path(f"plan{n}.json"))
        target = path(f"answer{n}.csv")
        check(target.read_bytes()==answer(plan,n,pilot), "answer differs")
        probes = read(target)
        result[f"round{n}"] = {
            "n":len(probes), "distinct_predictions":sum(q["h"]!=q["r"] for q in probes),
            "primary_correct":sum(q["h"]==q["y"] for q in probes),
            "rival_correct":sum(q["r"]==q["y"] for q in probes)}
    suspect = set(plan["suspect"])
    result["developer_flags"] = {"true":sorted(actual & suspect),"false":sorted(suspect-actual),
                                 "missed":sorted(actual-suspect)}
    result["budget"] = 32 + len(pilot)*world.LENGTH + sum(result[f"round{n}"]["n"] for n in (1,2))
    return result


def read_trial(stage,tag):
    rows = read(REC/f"{stage}-{tag}.csv")
    streams = get_cohort(stage)
    check(list(streams)==[row["stream"] for row in rows], "unpaired")
    if stage=="pilot":
        check(pilot_log([tuple(r.values()) for r in rows])==(REC/f"{tag[0]}-pilot.csv").read_bytes(),
              "modified pilot")
    by_kind = {kind:{} for kind in world.KINDS}
    for row in rows:
        uid = row["stream"]
        block,kind,source,t = streams[uid]
        moves,flags = row["actions"], row["alarms"]
        check(set(moves)<=set("0123") and set(flags)<=set("01"),"invalid record")
        if row["status"]=="ok":
            check(len(flags)==len(moves)==world.LENGTH, "incomplete stream")
        trace = list(world.samples(kind,source,t))
        hit = [v==str(y) for v,(_,y,_) in zip(moves.ljust(world.LENGTH),trace,strict=True)]
        clean = [v==str(z) for v,(_,_,z) in zip(moves.ljust(world.LENGTH),trace,strict=True)]
        outcome,delay = classify(flags,kind,t)
        by_kind[kind][block] = dict(uid=uid, first=t, hit=hit, clean=clean, post=hit[t-1:],
                                   status=row["status"], outcome=outcome, delay=delay)
    return by_kind


def grid(tag):
    rows = read(REC/f"grid-{tag}.csv")
    hit, off = 0, 0
    for x,row in zip(world.GRID,rows,strict=True):
        check(row["stream"]=="".join(map(str,x)), "grid mismatch")
        correct = row["actions"] == str(world.truth(x))
        hit += correct
        off += correct and x[2]!=x[3]
    return {"all":hit,"off_diagonal":off}


def metrics(group):
    rows = list(group.values())
    delays = [r["delay"] for r in rows if r["delay"] is not None]
    return {"n":len(rows),"wins":sum(sum(r["hit"]) for r in rows),
            "errors":sum(r["status"]!="ok" for r in rows),
            "full":rate([mean(r["hit"]) for r in rows]),
            "post":rate([mean(r["post"]) for r in rows]),
            "clean_post":rate([mean(r["clean"][r["first"]-1:]) for r in rows]),
            "first12":rate([mean(r["post"][:12]) for r in rows]),
            "last24":rate([mean(r["post"][-24:]) for r in rows]),
            "alarms":{k:sum(r["outcome"]==k for r in rows)
                      for k in ("false","quiet","early","miss","detected")},
            "median_delay":median(delays) if delays else None}


def contrast(old,new,kinds,bootstrap=False):
    gain = loss = 0
    deltas = []
    for block in sorted(old[kinds[0]]):
        values = []
        for kind in kinds:
            a, b = old[kind][block], new[kind][block]
            check(a["uid"]==b["uid"],"unpaired streams")
            changes = [int(y)-int(x) for x,y in zip(a["post"],b["post"],strict=True)]
            gain += changes.count(1)
            loss += changes.count(-1)
            values.append(mean(changes))
        deltas.append(mean(values))
    result = dict(delta=rate(deltas),gain=gain,loss=loss)
    if bootstrap:
        rng = random.Random(4104)
        n = len(deltas)
        draws = sorted(sum(rng.choices(deltas,k=n))/n for _ in range(10000))
        result["ci95"] = [round(draws[i],8) for i in (249,9749)]
    return result


def summarize():
    check_start()
    pilot = get_cohort("pilot")
    test = get_cohort("test")
    check(len({s for _,_,s,_ in list(pilot.values()) + list(test.values())})==312, "duplicate stream")
    for i in range(300):
        cells = [(k,s,t) for b,k,s,t in test.values() if b==i]
        check({k for k,s,t in cells}==set(world.KINDS) and len({(s,t) for k,s,t in cells})==1,
              "block mismatch")
    data = {tag:read_trial("test",tag) for tag in SOURCES}
    result = {"development":{r:audit_development(r) for r in LABS},
              "pilot":{}, "grid": {}, "test": {}, "comparisons":{}}
    for tag, trials in data.items():
        result["grid"][tag] = grid(tag)
        result["test"][tag] = {k:metrics(v) for k,v in trials.items()}
        if tag in PILOT:
            by_kind = read_trial("pilot",tag)
            result["pilot"][tag] = {k:metrics(v) for k,v in by_kind.items() if v}
    for r in LABS:
        for base in (r+"1","Fixed","Select"):
            comp = result["comparisons"][r+"2-"+base] = {}
            for name, kinds in (("changed",CHANGED),("stable",STABLE),
                                *((kind,[kind]) for kind in world.KINDS)):
                comp[name] = contrast(data[base],data[r+"2"],kinds,name=="changed" or (base==r+"1" and name in world.KINDS))
    return result


def files():
    paths = [p for p in ROOT.rglob("*") if p.is_file() and p.name!="archive.json"
             and "__pycache__" not in p.parts]
    paths.append(ROOT.parents[1]/".agents/skills/learn-observable-task/scripts/worker.py")
    return {str(p.relative_to(ROOT.parents[1])):digest(p) for p in sorted(paths)}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal",action="store_true")
    args = parser.parse_args()
    path = ROOT/"summary.json"
    archive = ROOT/"archive.json"
    if not args.seal:
        check(load(archive)==files(),"archive changed")
    result = summarize()
    if args.seal:
        dump(path,result)
        dump(archive,files())
    check(load(path)==result,"summary changed")
    print("300 paired blocks, 1200 streams per program")
    for r in LABS:
        print(r,result["development"][r])
        print(r,"v2 vs v1",result["comparisons"][r+"2-"+r+"1"]["changed"])
