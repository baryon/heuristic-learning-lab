"""Coordinate paired reviewers. Only the host sees the mapping and withheld results."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"forecast"))
from host import (OLD, TASKS, keep, obj, load, sha, episode, require, old_cases, load_task,
                  prediction, policy, FIELDS, locked as previous_lock, ROOT as PREV)
sys.path.insert(0,str(PREV))
from analyze import stats, paired_rows, brier

IDS = "123"
PANELS = "1234567"
PEOPLE = "BC"
CODES = [i+a for i in IDS for a in PANELS]
ALL = [i+a for i in IDS for a in "A"+PANELS]
DEV = ["train","confirm","validation"]
TEST = ["test"+str(t) for t in range(10)]
FINAL = TEST+["stress"]
SIZES = dict(zip(DEV+FINAL,[100,30,100]+[300]*11,strict=True))
LOCK = ROOT/"lock.json"
MAP = ROOT/"mapping.json"
RECORD = ROOT/"records"
EDITS = {
    "16":[("-gross[sum(w)]","")],
    "17":[("5.95*","3.50*")],
    "26":[("4**8","3**8"),("((x >> block) << 1)","(x >> block)"),("4**max","3**max")],
    "27":[("min(s, 18)","min(s, 13)")],
    "36":[("green[h+60:h+64].count(255)","3")],
    "37":[("payoff = v + 2*(hot==r)","payoff = v")],
}


def source(g):
    i,a = g
    if a=="A":
        return OLD/"records"/i/"v0.py"
    if a in "1234":
        arm,n = divmod(int(a)-1,2)
        return OLD/"records"/(i+"G"+str(arm))/str(n+1)/"candidate.py"
    if a=="5":
        return PREV/"records"/(i+"B")/"candidate.py"
    return ROOT/"controls"/(g+".py")


def fingerprint(paths):
    return {os.path.relpath(p,ROOT):sha(p) for p in paths}


def prepare():
    for g,changes in EDITS.items():
        s = source(g[0]+"A").read_text()
        for a,b in changes:
            require(s.count(a)==(2 if a=="5.95*" else 1),a)
            s = s.replace(a,b)
        keep(source(g),s.encode())
    for g in ALL:
        policy(source(g))
    paths = [ROOT/k for k in ["protocol.md","assignment.md","coordinate.py"]]
    paths += [source(g) for g in ALL]
    paths += [PREV/k for k in ["lock.json","host.py","analyze.py"]]
    paths += sorted((PREV/"cases").glob("*/*.json"))
    if not LOCK.exists():
        obj(LOCK,dict(commit="88c3fd901ef1351fc4bfa5d92243c79320317532",time=time.time_ns(),
                      sizes=SIZES,files=fingerprint(paths)))
    if not MAP.exists():
        shuffled = {i:secrets.SystemRandom().sample(PANELS,len(PANELS)) for i in IDS}
        obj(MAP,{j:[i+shuffled[i][int(j)-1] for i in IDS] for j in PANELS})
    stamp("map",[MAP])


def check_lock():
    previous_lock()
    lock = load(LOCK)
    require(lock["sizes"]==SIZES,"budgets")
    for path,h in lock["files"].items():
        require(sha(ROOT/path)==h,path)
    groups = load(MAP)
    require(sorted(groups)==list(PANELS) and sorted(sum(groups.values(),[]))==CODES,"coverage")
    require(all("".join(g[0] for g in v)==IDS for v in groups.values()),"panels")
    require(stamp("map",[MAP],True)>lock["time"],"mapping time")


def stamp(name,paths,check=False):
    p = ROOT/"receipts"/(name+".json")
    hashes = fingerprint(paths)
    if not p.exists() and not check:
        obj(p,dict(time=time.time_ns(),files=hashes))
    data = load(p)
    require(data["files"]==hashes,"receipt "+name)
    return data["time"]


def casefile(i,k):
    return ROOT/"cases"/i/(k+".json")


def draw(keys,check=False):
    for i in IDS:
        task = load_task(TASKS/i)
        seeds,seen = old_cases(i,task)
        for f in (PREV/"cases"/i).glob("*.json"):
            for seed,sid in load(f)["pairs"]:
                seeds.add(seed)
                seen.add(sid)
        for k,n in SIZES.items():
            p = casefile(i,k)
            mode = "stress" if k=="stress" else "standard"
            if not p.exists() and k not in keys:
                continue
            if not p.exists():
                require(not check,"missing draw")
                pairs,local,layouts = [],set(),set()
                for _ in range(n*100):
                    seed = secrets.randbits(63)
                    if seed in seeds or seed in local:
                        continue
                    sid = task.make(seed,mode).case_id
                    if sid in seen or sid in layouts:
                        continue
                    pairs.append([seed,sid])
                    local.add(seed)
                    layouts.add(sid)
                    if len(pairs)==n:
                        break
                require(len(pairs)==n,"insufficient distinct cases")
                obj(p,dict(time=time.time_ns(),pairs=pairs))
            pairs = load(p)["pairs"]
            require(len(pairs)==n,"budget")
            for seed,sid in pairs:
                require(seed not in seeds and sid not in seen,"overlap")
                require(task.make(seed,mode).case_id==sid,"layout")
                seeds.add(seed)
                seen.add(sid)


def result(g,k):
    return ROOT/"results"/g/(k+".json")


def rows(g,k):
    b = load(result(g,k))
    f = casefile(g[0],k)
    require(b["source"]==sha(source(g)) and b["cases"]==sha(f),"input mismatch")
    require(b["fields"]==list(FIELDS),"result schema")
    return [dict(seed=s,case=c,**dict(zip(FIELDS,r,strict=True)))
            for (s,c),r in zip(load(f)["pairs"],b["rows"],strict=True)]


def evaluate(job):
    g,k,verify = job
    path = result(g,k)
    if not verify and path.exists():
        rows(g,k)
        return
    f = casefile(g[0],k)
    task = load_task(TASKS/g[0])
    values = []
    start = time.monotonic()
    for seed,sid in load(f)["pairs"]:
        r,_ = episode(task,source(g),seed,"stress" if k=="stress" else "standard")
        require(r["case"]==sid,"opening")
        values.append(r)
    if verify:
        for r,saved in zip(values,rows(g,k),strict=True):
            r["mode"] = saved["mode"]
            require(r==saved,"changed trajectory "+g+" "+k)
    else:
        data = dict(source=sha(source(g)),cases=sha(f),seconds=time.monotonic()-start,
                    fields=FIELDS,rows=[[r[key] for key in FIELDS] for r in values])
        keep(path,(json.dumps(data,separators=(",",":"))+"\n").encode())


def run(keys,verify=False):
    jobs = [(g,k,verify) for k in keys for g in ALL]
    with ProcessPoolExecutor(max_workers=16) as pool:
        list(pool.map(evaluate,jobs))
    print("checked" if verify else "evaluated",len(jobs),"batches",flush=True)


def packet(g,k):
    a,c = rows(g[0]+"A",k),rows(g,k)
    return dict(summary=stats(paired_rows(a,c)),
                rows=[[int(x["status"]=="won"),x["score"],int(y["status"]=="won"),y["score"]]
                      for x,y in zip(a,c,strict=True)])


def inputs(p,extra=False):
    doc = {"assignment.md":(ROOT/"assignment.md").read_bytes()}
    for g in load(MAP)[p[0]]:
        i = g[0]
        doc[i+"/task.json"] = (TASKS/i/"task.json").read_bytes()
        doc[i+"/parent.py"] = source(i+"A").read_bytes()
        doc[i+"/candidate.py"] = source(g).read_bytes()
        doc[i+"/train.json"] = (json.dumps(packet(g,"train"))+"\n").encode()
        if extra:
            doc[i+"/extra.json"] = (json.dumps({k:packet(g,k) for k in DEV[1:]})+"\n").encode()
    return doc


def deliver(work,p,extra=False):
    for key,data in inputs(p,extra).items():
        keep(work/p/key,data)


def path_for(p,name):
    return RECORD/p/(name+".json")


def validate(doc):
    require(sorted(doc)==list(IDS),"missing task")
    for i in IDS:
        prediction(doc[i])


def register(work,p,name):
    j = p[0]
    extra = name=="last" and load(path_for(j,"coin"))["extra"]==p
    files = inputs(p,extra)
    if name=="last":
        files["first.json"] = path_for(p,"first").read_bytes()
    files[name+".json"] = (work/p/(name+".json")).read_bytes()
    require({str(f.relative_to(work/p)):f.read_bytes() for f in (work/p).rglob("*") if f.is_file()}==files,
            "workspace changed "+p)
    doc = load(work/p/(name+".json"))
    validate(doc)
    dest = path_for(p,name)
    keep(dest,files[name+".json"])
    stamp(name+p,[dest])
    print(name,p,[doc[i]["p"] for i in IDS])


def assign(work,j):
    for a in PEOPLE:
        register(work,j+a,"first")
    dest = path_for(j,"coin")
    if not dest.exists():
        obj(dest,dict(extra=j+secrets.choice(PEOPLE)))
    stamp("coin"+j,[dest])
    who = load(dest)["extra"]
    deliver(work,who,True)
    print("extra",who,flush=True)


def batches(keys):
    return [result(g,k) for k in keys for g in ALL]


def collect(work):
    draw(DEV)
    run(DEV)
    stamp("ready",[casefile(i,k) for i in IDS for k in DEV]+batches(DEV))
    for j in PANELS:
        for a in PEOPLE:
            deliver(work,j+a)


def finish():
    for j in PANELS:
        for a in PEOPLE:
            p = j+a
            stamp("last"+p,[path_for(p,"last")],True)
    stamp("analysis",[ROOT/"score.py"])
    draw(FINAL)
    stamp("final",[casefile(i,k) for i in IDS for k in FINAL])
    run(FINAL)
    stamp("finished",batches(FINAL))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("action",choices=["start","coin","last","final"])
    cli.add_argument("panel",choices=list(PANELS),nargs="?")
    args = cli.parse_args()
    if args.action=="start":
        prepare()
    check_lock()
    if args.action=="start":
        collect(args.work)
    elif args.action=="coin":
        assign(args.work,args.panel)
    elif args.action=="last":
        for a in PEOPLE:
            register(args.work,args.panel+a,"last")
    else:
        finish()
