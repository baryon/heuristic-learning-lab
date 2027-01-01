"""Record one independent development turn per arm and stage only visible feedback."""
from pathlib import Path
import argparse
import difflib
import json
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,TASK,GEN,RECORD,REPO,check,files,seal,load,keep,obj,sha
from evaluate import source,visible,rows,evaluate,passes,brief
from start import ASSIGN,ARMS

sys.path.insert(0,str(GEN/"scripts"))
from bundle import inspect_source


def path(a,n):
    return RECORD/a/f"v{n}.json"


def decision(a,n):
    return ROOT/"decisions"/(a+str(n)+".json")


def progress(a,n):
    best = a+"v0"
    streak = 0
    for k in range(1,n+1):
        seal("decision-"+a+str(k))
        if load(decision(a,k))["promoted"]:
            best,streak = a+"v"+str(k),0
        else:
            streak += 1
    data = rows("train",best)
    done = n>=3 or streak>=2 or all(r["status"]=="won" for r in data)
    return best,done


def active(n):
    return [a for a in ARMS if not n or not progress(a,n-1)[1]]


def record_plan(work,a,n):
    if n:
        seal("decision-"+a+str(n-1))
    else:
        seal("train-base")
    names = [f"v{n}.plan.md"] if n else ["decision.md","v0.plan.md"]
    folder = work/a
    check(not (folder/f"v{n}.py").exists(),"already implemented")
    for name in names:
        keep(RECORD/a/name,(folder/name).read_bytes())
    seal("plan-"+a+str(n),[RECORD/a/p for p in names]+[ROOT/"develop.py"])


def audit_candidate(a,n):
    name = a+"v"+str(n)
    entry = load(path(a,n))
    route = entry["route"]
    check(route in ("model","hybrid","code") and entry["notes"],"route")
    check(load(ASSIGN)[a]=="adaptive" or route=="code","restricted arm")
    sims = [load(path(a,k))["simulations"] for k in range(n+1)]
    check(all(type(x)==int and x>=0 for x in sims) and sum(sims)<=3000000,"simulation budget")
    info = inspect_source(source(name).read_bytes(),route,None if route=="code" else "COEFFICIENTS")
    if route=="hybrid":
        inspect_source(source(name+"_ablate").read_bytes(),"code",None)
    check(info["parameters"]<=8192,"learned size")
    return info


def record_candidate(work,a,n):
    seal("plan-"+a+str(n))
    folder = work/a
    label = f"v{n}"
    src = folder/(label+".py")
    compile(src.read_bytes(),str(src),"exec")
    artifacts = []
    for f in files(folder):
        if f.name.startswith(label+".") or f.name.startswith(label+"_"):
            if f.name.endswith((".visible.json",".plan.md")):
                continue
            dest = RECORD/a/f.name
            keep(dest,f.read_bytes())
            artifacts.append(dest)
    check(path(a,n) in artifacts,"metadata")
    model = audit_candidate(a,n)
    parent = progress(a,n-1)[0] if n else "base"
    patch = ROOT/"patches"/(a+label+".patch")
    lines = difflib.unified_diff(source(parent).read_text().splitlines(),src.read_text().splitlines(),
                                 parent,a+label,lineterm="")
    keep(patch,("\n".join(lines)+"\n").encode())
    seal("source-"+a+str(n),artifacts+[patch])
    print(a,n,model)


def budget(name,group):
    return passes(rows(group,name)) and source(name).stat().st_size+50000<=524288


def choice(a,n):
    name = a+"v"+str(n)
    if not n:
        return dict(name=name,parent="base",promoted=True)
    parent = progress(a,n-1)[0]
    k = "confirm"+str(n)
    x,y = [brief(rows("train",v)) for v in (parent,name)]
    good = (budget(name,"train") and budget(name,k)
            and y["stress"]>x["stress"] and y["standard"][0]>=x["standard"][0]-1
            and brief(rows(k,name))["stress"]>brief(rows(k,parent))["stress"])
    return dict(name=name,parent=parent,promoted=good)


def run_round(work,n):
    arms = active(n)
    check(arms,"both stopped")
    for a in arms:
        record_candidate(work,a,n)
    seal("pair-"+str(n),[source(a+"v"+str(n)) for a in arms])
    evaluate("train",[a+"v"+str(n) for a in arms])
    if n:
        evaluate("confirm"+str(n),[v for a in arms for v in (progress(a,n-1)[0],a+"v"+str(n))])
    for a in arms:
        verdict = choice(a,n)
        obj(decision(a,n),verdict)
        seal("decision-"+a+str(n),[decision(a,n)])
        obj(work/a/f"v{n}.visible.json",visible(verdict["name"]))
        print(a,verdict,progress(a,n))


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("stage",choices=("plan","run"))
    cli.add_argument("n",type=int)
    args = cli.parse_args()
    if args.stage=="plan":
        for arm in active(args.n):
            record_plan(args.work,arm,args.n)
    else:
        run_round(args.work,args.n)
