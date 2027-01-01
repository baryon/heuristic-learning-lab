"""Hold every physical outcome fixed while reversing the meaning of the marks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from random import Random
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PRIOR = ROOT.parent/"drift"
sys.path.insert(0,str(PRIOR))
from trial_drift import (play,ROLES,ARMS,TOOLS,LENGTH,history,check,load,dump,write,digest,
                         seeds as old_seeds,target,read,targeted)
from factory import fault,HIGH,LOW,WIDTH

N = 128
KINDS = ("stable","swap","noise","late")


def deps():
    return {"drift":digest(PRIOR/"archive.json"),"protocol.md":digest(ROOT/"protocol.md"),
            "relabel.py":digest(ROOT/"relabel.py")}


def seeds(create=False):
    old = history().union(old_seeds())
    check(all(digest(PRIOR/n)==v for n,v in load(PRIOR/"archive.json").items()),"T27")
    if create:
        dump(R/"lock.json",dict(time=time.time_ns(),files=deps()))
        dump(R/"seeds.json",dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(N)]))
    lock = load(R/"lock.json")
    info = load(R/"seeds.json")
    items = info["seeds"]
    check(lock["files"]==deps() and lock["time"]<info["time"],"seal")
    check(len(set(items))==len(items)==N and not old.intersection(items),"fresh")
    return items


def machines(seed):
    rng = Random(seed)
    point = rng.randint(211,285)
    hot = rng.randrange(2)
    paths = {k:[] for k in KINDS}
    for i in range(1,LENGTH+1):
        old = rng.choice(TOOLS)
        high = rng.randrange(2)
        rate = HIGH if high else LOW
        actual = fault(old,rng.randrange(100),rate)
        random_mark = rng.choice("AB")
        constant = "AB"[hot if high else 1-hot]
        opposite = "B" if constant=="A" else "A"
        visible = (constant,constant if i<point else opposite,
                   random_mark,random_mark if i<point else opposite)
        for k,m in zip(KINDS,visible,strict=True):
            paths[k].append((old,m,actual,rate))
    return point,"AB"[hot],paths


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
        rows = list(pool.map(run_one,seeds(create)))
    check(rows==records(rows if create else None),"replay")
    errors = [v["error"] for row in rows for v in row.values() if v["error"]]
    print(len(rows),"blocks",sum(map(len,rows)),"series",len(errors),"errors",errors[:3])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
