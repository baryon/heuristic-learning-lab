"""Stage a blinded discovery, prospective check and independent transfer test."""
import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
from functools import cache
import gzip
import json
from pathlib import Path
import secrets
import signal
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PRIOR = ROOT.parent/"badges"
sys.path.insert(0,str(PRIOR))
from relabel import (ROLES,TOOLS,LENGTH,HIGH,LOW,WIDTH,history,check,load,dump,write,digest,
                     seeds as badge_seeds,old_seeds,machines as paired,read,target,targeted)
from factory import machines as original
from trial_drift import ALLOW,encode,expired,Timeout,program as previous,play as prior_play
import trial_drift

N = 96
KINDS = ("same","different","reverse","swap","noise","rise")
CHECK = 160
STAGES = ("logs","test","final")


def machines(seed):
    a,hot,b = paired(seed)
    paths = {k:[] for k in KINDS[:3]}
    for i,(old,m,f,h) in enumerate(b["noise"],1):
        for k,v in paths.items():
            invert = k=="different" or (k=="reverse" and i>=a)
            if v:
                prev = v[-1][1]
                mark = prev if (h==HIGH)!=invert else ("A" if prev=="B" else "B")
            else:
                mark = m
            v.append((old,mark,f,h))
    c,_,extra = original(seed)
    paths.update(swap=b["swap"],noise=b["noise"],rise=extra["rise"])
    return {k:(c if k=="rise" else a) for k in paths},paths


def names(j):
    if j==0:
        return ["protocol.md","brief.md","discovery.py"]
    stage = (("hypothesis.md","probe.py"),("note.md","revised.py"))[j-1]
    return [f"record/{r}/{n}" for r in ROLES for n in stage]+[f"record/{STAGES[j-1]}-receipt.json"]


def deps(j):
    d = {n:digest(ROOT/n) for n in names(j)}
    if j==0:
        d["badges"] = digest(PRIOR/"archive.json")
    return d


def seeds(j,create=False):
    old = history().union(old_seeds(),badge_seeds())
    check(all(digest(PRIOR/n)==v for n,v in load(PRIOR/"archive.json").items()),"T28")
    stamp = 0
    for stage in range(j+1):
        name = STAGES[stage]
        meta,draw = R/(name+"-lock.json"),R/(name+"-seeds.json")
        n = (4,1,N)[stage]
        if stage==j and create:
            dump(meta,dict(time=time.time_ns(),files=deps(stage)))
            dump(draw,dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(n)]))
        d,s = load(meta),load(draw)
        items = s["seeds"]
        check(stamp<d["time"]<s["time"] and d["files"]==deps(stage),"seal")
        check(len(set(items))==len(items)==n and not old.intersection(items),"new draws")
        old.update(items)
        stamp = s["time"]
        if stage<j:
            receipt = load(R/(name+"-receipt.json"))
            check(receipt["time"]>stamp and all(digest(R/p)==h for p,h in receipt["files"].items()),"delivery")
            stamp = receipt["time"]
    return items


@cache
def program(role,name):
    p = R/role/name
    check(p.stat().st_size<=20000,"size")
    tree = ast.parse(p.read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            check(all(t.name in ALLOW for t in node.names),p)
        if isinstance(node,ast.ImportFrom):
            check(not node.level and node.module in ALLOW,p)
    return compile(tree,str(p),"exec")


def visible(role,path):
    res = prior_play(role,"auto",path)
    check(not res["error"],res["error"])
    return [[o,m,res["usual"][i],res["proposal"][i*12:i*12+12],res["slots"][i*12:i*12+12]]
            for i,(o,m,_,_) in enumerate(path)]


def confirm(role,path):
    ns = {"__name__":"probe"}
    exec(program(role,"probe.py"),ns)
    seen = []
    for i,(o,m,f,h) in enumerate(path[:CHECK],1):
        q = ns["choose"]([x[:] for x in seen],i,o,m)
        target(q)
        seen.append([o,m,q,read(q,f)])
    return seen


def deliver(stage,work=None):
    create = work is not None
    if create and stage:
        for n in names(stage):
            if n.endswith("/test-receipt.json") or n.endswith("/logs-receipt.json"):
                continue
            write(ROOT/n,(work/Path(n).relative_to("record")).read_bytes())
    ss = seeds(stage,create)
    if stage==2:
        return
    files = {}
    for r in ROLES:
        data = ([visible(r,machines(s)[1]["same"]) for s in ss] if stage==0
                else confirm(r,machines(ss[0])[1]["same"]))
        name = STAGES[stage]+".json"
        p = R/r/name
        if create:
            dump(p,data)
        check(load(p)==data,"evidence")
        files[r+"/"+name] = digest(p)
    receipt = R/(STAGES[stage]+"-receipt.json")
    if create:
        dump(receipt,dict(time=time.time_ns(),files=files))
    doc = load(receipt)
    check(doc["files"]==files and doc["time"]>load(R/(STAGES[stage]+"-seeds.json"))["time"],"receipt")
    if create:
        for r in ROLES:
            if stage==0:
                (work/r).mkdir()
                for p,n in [(ROOT/"brief.md","brief.md"),(trial_drift.ROOT/"brief.md","previous.md"),
                            (trial_drift.R/r/"policy.py","policy.py")]:
                    write(work/r/n,p.read_bytes())
            write(work/r/name,(R/r/name).read_bytes())


def revised(role,arm,path):
    usual,tapes,slots = [],[],[]
    error = ""
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,6)
    try:
        ns = {"__name__":"policy"}
        exec(program(role,"revised.py"),ns)
        memory = encode(ns["start"](len(path)))
        for i,(old,mark,fault,_) in enumerate(path,1):
            args = i,old,mark
            u,q = ns["choose"](json.loads(memory),*args)
            check(isinstance(u,str) and len(u)==1 and u in TOOLS,"usual")
            target(q)
            actual = q if arm=="auto" else targeted(u)
            y = read(actual,fault)
            memory = encode(ns["update"](json.loads(memory),*args,actual,y))
            usual.append(u)
            tapes.append(q)
            slots.append(y)
    except (Exception,Timeout) as exc:
        error = type(exc).__name__+" "+str(exc)[:150]
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
    return dict(usual="".join(usual),proposal="".join(tapes),slots="".join(slots),error=error)


def run_one(seed):
    _,paths = machines(seed)
    out = {}
    for k,path in paths.items():
        for r in ROLES:
            out[f"{r}-{k}-old"] = prior_play(r,"auto",path)
            out[f"{r}-{k}-new"] = revised(r,"auto",path)
            if k in ("same","different"):
                out[f"{r}-{k}-usual"] = revised(r,"usual",path)
    return out


def records(create=None):
    file = R/"series.json.gz"
    p = R/"receipt.json"
    if create is not None:
        write(file,gzip.compress(json.dumps(create,separators=(",",":")).encode(),compresslevel=6,mtime=0))
        dump(p,dict(time=time.time_ns(),hash=digest(file)))
    d = load(p)
    check(load(R/"final-seeds.json")["time"]<d["time"] and d["hash"]==digest(file),"receipt")
    return json.loads(gzip.decompress(file.read_bytes()))


def run(create,jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_one,seeds(2)))
    check(rows==records(rows if create else None),"replay")
    errors = [v["error"] for row in rows for v in row.values() if v["error"]]
    print(len(rows),"blocks",sum(map(len,rows)),"series",len(errors),"errors",errors[:3])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=[*STAGES,"rerun"],nargs="?",default="rerun")
    cli.add_argument("--work",type=Path)
    cli.add_argument("--jobs",type=int,default=12)
    args = cli.parse_args()
    if args.action=="rerun":
        deliver(0)
        deliver(1)
        run(False,args.jobs)
    else:
        check(args.work is not None,"work directory")
        deliver(STAGES.index(args.action),args.work)
        if args.action=="final":
            run(True,args.jobs)
