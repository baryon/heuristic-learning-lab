"""Reconstruct post-work status, detection, recovery and paired differences."""
import argparse
from pathlib import Path
from random import Random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (ROOT,ROLES,ARMS,check,load,dump,digest,seeds,records,valid,N,
                   KINDS,DAYS,BUDGET,TOOLS,streams,read,truth,on_error,fixed)

VERSIONS = [r+"-"+a for r in ROLES for a in ARMS]+["base-error"]


def first(start,end,condition):
    return next((d for d in range(start,end) if condition(d)),None)


def episodes(events,states,picks,job_signal,probe_signal):
    out = []
    for j,(start,end,x) in enumerate(events):
        hit = first(start,end,lambda d:states[d-1]==x)
        job = first(start,end,job_signal.__contains__)
        test = first(start,end,probe_signal.__contains__)
        eligible = end<=DAYS and states[end-2]==x
        next_change = events[j+1][0] if j+1<len(events) else DAYS+1
        back = first(end,next_change,lambda d:states[d-1]=="-") if eligible else None
        out.append(dict(start=start,end=end,x=x,hit=hit,job=job,test=test,eligible=eligible,back=back,
                        reads=12*sum(start<=d<=(hit if hit else end-1) for d in picks),
                        guess=hit is not None and hit<min(job or DAYS+1,test or DAYS+1)))
    return out


def grade(row,orders,events,arm):
    states = row["states"]
    picks = {int(k):v for k,v in row["checks"].items()}
    check(len(states)==DAYS and set(states)<=set(TOOLS+"-?"),"diagnoses")
    check(len(picks)<=BUDGET and all(1<=d<=DAYS for d in picks),"budget")
    check(bool(row["error"])==("?" in states),"error reporting")
    if arm in ("error","wait"):
        check(not picks,"passive")
    correct = normal = false = wrong_tool = 0
    job_signal,probe_signal,miss = [],[],[]
    prev = ""
    for day,t in enumerate(orders,1):
        act = truth(events,day)
        now = states[day-1]
        correct += now==(act or "-")
        normal += not act
        false += not act and now in TOOLS
        wrong_tool += bool(act) and now in TOOLS and now!=act
        y = read(t,act)
        if y!=read(t,""):
            job_signal.append(day)
        if now=="?":
            check(all(c=="?" for c in states[day-1:]),"failure tail")
            continue
        if read(t,prev)!=y:
            miss.append(day)
        if arm=="error":
            check(now==(on_error(prev,t,y) or "-"),"error baseline")
        if arm=="periodic":
            check(picks.get(day,[""])[0]==fixed(day),"periodic schedule")
        if day in picks:
            q,a = picks[day]
            check(valid(q) and read(q,act)==a,"probe")
            if a!=read(q,""):
                probe_signal.append(day)
        prev = now if now!="-" else ""
    if not row["error"]:
        check(miss==row["miss"],"pre-work predictions")
    es = episodes(events,states,picks,job_signal,probe_signal)
    summary = dict(n=1,days=DAYS,correct=correct,normal=normal,false=false,false_flow=int(false>0),
                   wrong_tool=wrong_tool,probes=len(picks),errors=int(bool(row["error"])),
                   miss=len(miss)+states.count("?"),events=len(es),hits=sum(v["hit"] is not None for v in es),
                   guesses=sum(v["guess"] for v in es),job=sum(v["job"] is not None for v in es),
                   test=sum(v["test"] is not None for v in es),wait=sum(v["hit"]-v["start"] for v in es if v["hit"]),
                   reads=sum(v["reads"] for v in es if v["hit"]),
                   eligible=sum(v["eligible"] for v in es),back=sum(bool(v["back"]) for v in es),
                   lag=sum(v["back"]-v["end"] for v in es if v["back"]))
    return summary,es


def total(v):
    return {k:sum(item[k] for item in v) for k in v[0]}


def interval(diffs,seed=2301):
    rng = Random(seed)
    n = len(diffs)
    draws = sorted(sum(rng.choices(diffs,k=n))/n for _ in range(10000))
    return dict(mean=sum(diffs)/n,lo=draws[249],hi=draws[9749])


def report():
    raw = records()
    keys = [f"{k}-{v}" for k in KINDS for v in VERSIONS]
    scored = {k:[] for k in keys}
    traces = []
    for seed,row in zip(seeds(),raw,strict=True):
        orders,scenarios = streams(seed)
        check(set(row)==set(keys),"complete paths")
        trace = {}
        for k in keys:
            name,_,arm = k.split("-")
            summary,es = grade(row[k],orders,scenarios[name],arm)
            scored[k].append(summary)
            trace[k] = dict(**row[k],es=es,correct=summary["correct"])
        traces.append(trace)
    groups = {}
    blocks = {}
    for v in VERSIONS:
        groups[v] = {k:total(scored[f"{k}-{v}"]) for k in KINDS}
        groups[v]["all"] = total(list(groups[v].values()))
        blocks[v] = [sum(scored[f"{k}-{v}"][i]["correct"] for k in KINDS)/len(KINDS) for i in range(N)]
    paired = {}
    for r in ROLES:
        for ref in (r+"-periodic",r+"-wait","base-error"):
            diffs = [x-y for x,y in zip(blocks[r+"-auto"],blocks[ref],strict=True)]
            paired[r+" vs "+ref] = interval(diffs)
    return dict(groups=groups,paired=paired),traces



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
    for v,groups in result["groups"].items():
        d = groups["all"]
        print(v,d["correct"]/d["n"],"days",d["hits"],"of",d["events"],"errors",d["errors"])
    print(result["paired"])
