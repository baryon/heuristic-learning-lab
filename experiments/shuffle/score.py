"""Recreate all T16 assignments and paired differences without running author code."""
import argparse
from collections import Counter
from pathlib import Path
import csv
import gzip
import random
import statistics
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (ROOT, ROLES, GROUPS, SIZE, N, KINDS, KNOWN, HIDDEN, KEYS, sample, check,
                   digest, dump, load, valid, config, observe, record)


def decode(role):
    seeds,common = config()
    blocks = []
    choices = {}
    with gzip.open(record(role),"rt") as f:
        rows = csv.DictReader(f)
        check(tuple(rows.fieldnames)==KEYS,"columns")
        for i,seed in enumerate(seeds):
            units,permutation = sample(seed)
            data = {}
            for j,k in enumerate(KINDS):
                t,orders,rnd = units[j]
                y = observe(t,k)
                actual = [observe(o,k) for o in orders]
                before = [name for name in KINDS if observe(t,name)==y]
                result = {}
                for mode in GROUPS:
                    row = next(rows)
                    check((int(row["block"]),row["kind"],row["mode"])==(i,k,mode),"index")
                    check((row["tape"],row["slots"])==(t,y),"log")
                    q,z,p = row["test"],row["answers"],row["prediction"]
                    check(valid(q,8) and observe(q,k)==z and valid(p,12*SIZE),"treatment")
                    if mode=="random":
                        check(q==rnd,"random")
                    if mode=="fixed":
                        check(q==common[role],"fixed")
                    if mode=="matched":
                        check(choices.setdefault((t,y),q)==q,"policy")
                    fits = [key for key in before if observe(q,key)==z]
                    check(k in fits,"missing truth")
                    right = sum(p[h*12:h*12+12]==truth for h,truth in enumerate(actual))
                    rejected = not any(x in KNOWN for x in fits)
                    check(row["novel"]==str(int(rejected)),"T15 alarm")
                    result[mode] = dict(q=q,z=z,correct=right,left=len(fits),alarm=int(rejected),
                                        new_alarm=int(rejected and any(x in KNOWN for x in before)),
                                        unique=int(len(fits)==1),
                                        unique_error=int(len(fits)==1 and right<SIZE))
                check(all(a["correct"]==b["correct"] for a in result.values() for b in result.values()
                          if a["q"]==b["q"]),"changed prediction for same probe")
                data[k] = dict(t=t,y=y,donor=KINDS[permutation[j]],modes=result)
            for k,v in data.items():
                check(v["modes"]["shuffled"]["q"]==data[v["donor"]]["modes"]["matched"]["q"],"pair")
            blocks.append(data)
        check(next(rows,None) is None,"extra rows")
    return blocks


def paired(diffs):
    rng = random.Random(1616)
    means = sorted(sum(rng.choices(diffs,k=N))/N for _ in range(10000))
    return dict(mean=statistics.mean(diffs),ci95=[means[249],means[9749]])


def aggregate(blocks,kinds,intervals):
    v = [block[k]["modes"] for block in blocks for k in kinds]
    report = {}
    for mode in GROUPS:
        metrics = {key:sum(row[mode][key] for row in v) for key in
                   ("correct","alarm","new_alarm","unique","unique_error")}
        metrics["same"] = sum(row["matched"]["q"]==row[mode]["q"] for row in v)
        metrics["remaining"] = dict(sorted(Counter(str(row[mode]["left"]) for row in v).items()))
        metrics["rate"] = metrics["correct"]*100/(SIZE*len(v))
        if mode!="matched":
            d = [row["matched"]["correct"]-row[mode]["correct"] for row in v]
            metrics.update(wins=sum(x>0 for x in d),losses=sum(x<0 for x in d),ties=d.count(0))
            if intervals:
                diffs = [100*sum(d[i:i+len(kinds)])/(len(kinds)*SIZE) for i in range(0,len(v),len(kinds))]
                metrics["matched_minus"] = paired(diffs)
        report[mode] = metrics
    return dict(n=len(v),scores=report)


def summary():
    result = {}
    for r in ROLES:
        blocks = decode(r)
        result[r] = {k:aggregate(blocks,group,True) for k,group in
                     (("all",KINDS),("known",KNOWN),("hidden",HIDDEN))}
        result[r]["by_kind"] = {k:aggregate(blocks,[k],False) for k in KINDS}
    return result


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    archive,stats = ROOT/"archive.json",ROOT/"summary.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    result = summary()
    if args.seal:
        dump(stats,result)
        dump(archive,manifest())
    check(load(stats)==result,"summary")
    for r,v in result.items():
        print(r,v["all"]["scores"]["shuffled"]["matched_minus"])
