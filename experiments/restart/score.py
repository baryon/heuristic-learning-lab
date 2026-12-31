"""Reconstruct T12 daily observations, score and matched contrasts."""
import argparse
import csv
import random
import statistics
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import ROOT, ROLES, REC, check, initial, seeds, digest, dump, load
from world import KINDS, MODES, BANDS, COUNT, DAYS, BUDGET, PERMS, config, days
from run import path


def replay(text,code):
    p = list("01234")
    seq = ""
    for i,x in enumerate(text):
        if i==8:
            p = list("01234")
        j = p.index(x)
        seq += str(j)
        if j<3:
            p.insert(0,p.pop(j))
        else:
            start = (j-3)*5
            p = [p[int(k)] for k in code[start:start+5]]
    return seq


@lru_cache(None)
def reference(role):
    with initial(role).open(newline="") as f:
        data = {r["decision"]:r["tape"] for r in csv.DictReader(f)}
    check(len(data)==14400,"missing T11 calibration")
    return data


def decode(row, role, seed, kind, band):
    mode = row["mode"]
    prior,_,_,first,end = config(seed)
    tests,answers = row["tests"].split("/"), row["answers"].split("/")
    check(len(tests)==len(answers)==DAYS,"dates")
    decisions = row["decisions"]
    failed = row["status"]!="ok"
    check(len(decisions)%10==0 and len(decisions)<=DAYS*10 and
          (failed or len(decisions)==DAYS*10), "incomplete")
    prev = prior
    left = 0 if mode=="passive" else BUDGET
    traces = []
    for j,(code,log,observed,order) in enumerate(days(seed,kind,band)):
        tape = tests[j]
        check(set(tape)<=set("01234") and len(tape)<=min(left,16),"overspent")
        check(replay(tape,code)==answers[j],"bad experiment")
        selected = decisions[10*j:10*(j+1)]
        wrong_log = observed!=replay(log,code)
        if selected:
            check(selected[:5] in PERMS and selected[5:] in PERMS,"invalid rule")
            if mode=="hold":
                check(not tape and selected==prior,"hold")
            if mode=="trigger":
                full = reference(role)[code] if replay(log,prev)!=observed else ""
                check(tape==full[:left],"wrong triggered actions")
                check(selected==(code if full and len(full)<=left else prev),"wrong triggered rule")
            points = sum(a==b for a,b in zip(replay(order,code),replay(order,selected),strict=True))
        else:
            check(failed and (not tape or 10*j==len(decisions)), "actions after failure")
            points = 0
        left -= len(tape)
        traces.append(dict(day=j+1, code=code, log=log, observed=observed, wrong_log=wrong_log,
                           decision=selected, correct=selected==code, points=points, tape=tape,
                           answers=answers[j], cost=len(tape), net=points-len(tape)))
        prev = selected
    return dict(trace=traces, first=first, end=end, error=int(failed),
                total=sum(d["net"] for d in traces), cost=sum(d["cost"] for d in traces))


def prefix(a,b,day):
    if not a["error"] and not b["error"]:
        check(a["trace"][:day-1]==b["trace"][:day-1],"inconsistent pre-change history")


def read_band(role, band, items):
    out = {m:{} for m in MODES}
    for k in KINDS:
        with path(role,k,band).open(newline="") as f:
            rows = list(csv.DictReader(f))
        for m in MODES:
            out[m][k] = []
        expected = ((i,m) for i in range(len(items)) for m in MODES)
        for row,(i,m) in zip(rows,expected,strict=True):
            check((int(row["i"]),row["mode"])==(i,m),"pairing")
            out[m][k].append(decode(row,role,items[i],k,band))
    for series in out.values():
        for i,seed in enumerate(items):
            _,_,_,first,end = config(seed)
            for k in KINDS[1:]:
                prefix(series["stable"][i],series[k][i],first)
            prefix(series["both"][i],series["return"][i],end)
    return out


def segment(r,kind,window):
    a = r["first"]-1
    b = r["end"]-1
    if window=="recovered":
        return r["trace"][b:]
    if window=="changed":
        return r["trace"][a:b if kind=="return" else DAYS]
    return r["trace"]


def event(subsets,key):
    times = [next((i for i,d in enumerate(seq) if d[key]),None) for seq in subsets]
    seen = [t for t in times if t is not None]
    return dict(hit=len(seen), miss=len(times)-len(seen),
                median=statistics.median(seen) if seen else None)


def stats(rows,kind):
    full = [row["trace"] for row in rows]
    out = dict(total=sum(r["total"] for r in rows),errors=sum(r["error"] for r in rows),
               cost=sum(r["cost"] for r in rows),tested=sum(r["cost"]>0 for r in rows),
               exhausted=sum(r["cost"]==BUDGET for r in rows),
               starts=sum(d["cost"]>0 for line in full for d in line),
               correct_days=sum(d["correct"] for line in full for d in line),
               every_day=sum(all(d["correct"] for d in line) for line in full))
    if kind in KINDS[2:]:
        out["before"] = sum(d["cost"] for r in rows for d in r["trace"][:r["first"]-1])
        for window in (["changed","recovered"] if kind=="return" else ["changed"]):
            periods = [segment(r,kind,window) for r in rows]
            out[window] = {k:event(periods,k) for k in ("cost","correct")}
        if kind=="return":
            selected = [r for r in rows if r["trace"][r["end"]-2]["correct"]]
            out["conditional"] = event([segment(r,kind,"recovered") for r in selected],"correct")
    return out


def paired(xs):
    n = len(xs)
    rng = random.Random(1212)
    samples = sorted(sum(rng.choices(xs,k=n))/n for _ in range(10000))
    return dict(mean=statistics.mean(xs), ci95=[samples[i] for i in (249,9749)])


def compare(auto,other):
    diffs = [0]*COUNT
    details = {}
    for k in KINDS:
        ds = []
        spent = 0
        for i,(a,b) in enumerate(zip(auto[k],other[k],strict=True)):
            ds.append(a["total"]-b["total"])
            diffs[i] += ds[-1]
            spent += a["cost"]-b["cost"]
        details[k] = dict(net=sum(ds), extra_cost=spent, gross=sum(ds)+spent,
                          wins=sum(d>0 for d in ds), ties=ds.count(0), losses=sum(d<0 for d in ds))
    return dict(overall=paired([x/len(KINDS) for x in diffs]), conditions=details)


def summarize():
    items = seeds()
    result = {}
    for role in ROLES:
        result[role] = {}
        for band in BANDS:
            series = read_band(role,band,items)
            scores = {m:{k:stats(rows,k) for k,rows in group.items()} for m,group in series.items()}
            contrasts = {m:compare(series["auto"],series[m]) for m in MODES[1:]}
            result[role][band] = dict(scores=scores, effects=contrasts)
    return result

def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    summary,archive = ROOT/"summary.json",ROOT/"archive.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    report = summarize()
    if args.seal:
        dump(summary,report)
        dump(archive,manifest())
    check(load(summary)==report,"summary mismatch")
    for role,row in report.items():
        for band,d in row.items():
            print(role,band,"errors",sum(s["errors"] for g in d["scores"].values() for s in g.values()))
            print({m:r["overall"] for m,r in d["effects"].items()})
