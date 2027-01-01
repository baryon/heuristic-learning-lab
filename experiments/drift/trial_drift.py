"""Run two monitoring policies on paired streams with actual or usual checks."""
import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
from functools import cache
import gzip
import json
from pathlib import Path
import signal
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from factory import N,LENGTH,KINDS,ARMS,TOOLS,machines
from seal_drift import R,ROOT,ROLES,check,load,dump,digest,write,verify,history
from repair import read,targeted,valid,encode
from trial import ALLOW,expired,Timeout


def seeds():
    stamp = verify(1)
    info = load(R/"seeds.json")
    items = info["seeds"]
    check(info["time"]>stamp and len(set(items))==len(items)==N,"draw")
    check(not set(items)&history(),"new seeds")
    return items


@cache
def program(role):
    p = R/role/"policy.py"
    check(p.stat().st_size<=20000,p)
    tree = ast.parse(p.read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            check(all(t.name in ALLOW for t in node.names),p)
        if isinstance(node,ast.ImportFrom):
            check(not node.level and node.module in ALLOW,p)
    return compile(tree,str(p),"exec")


@cache
def target(tape):
    check(valid(tape),"invalid tape")
    possible = [x for x in TOOLS if read(tape,"")!=read(tape,x)]
    check(len(possible)==1,"uninformative or ambiguous tape")
    return possible[0]


def play(role,arm,path):
    usual,tapes,slots = [],[],[]
    error = ""
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,6)
    try:
        ns = {"__name__":"policy"}
        exec(program(role),ns)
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
    paths = machines(seed)[2]
    return {f"{r}-{k}-{arm}":play(r,arm,path)
            for k,path in paths.items() for r in ROLES for arm in ARMS}


def records(create=None):
    file = R/"series.json.gz"
    p = R/"receipt.json"
    if create is not None:
        write(file,gzip.compress(json.dumps(create,separators=(",",":")).encode(),compresslevel=6,mtime=0))
        dump(p,dict(time=time.time_ns(),hash=digest(file)))
    d = load(p)
    check(load(R/"seeds.json")["time"]<d["time"] and d["hash"]==digest(file),"receipt")
    return json.loads(gzip.decompress(file.read_bytes()))


def run(create,jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_one,seeds()))
    check(rows==records(rows if create else None),"replay")
    errors = [v["error"] for row in rows for v in row.values() if v["error"]]
    print(len(rows),"blocks",sum(map(len,rows)),"series",len(errors),"errors",errors[:3])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
