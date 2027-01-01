"""Matched shift of the second change point on untouched T23/T24 code."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PRIOR = ROOT.parent/"followup"
sys.path.insert(0,str(PRIOR))
from intervene import (ROLES,streams,play,intervene,check,digest,load,write,dump,
                       DAYS,truth,read,inputs,targeted,PREV)

N = 256
WINDOW = 36
GAPS = (0,1,3,6,9,12,16,20,24)
ARMS = ("plan","focus","auto")


def deps():
    return {"followup":digest(PRIOR/"archive.json"),"protocol.md":digest(ROOT/"protocol.md"),
            "shift.py":digest(ROOT/"shift.py")}


def seeds(create=False):
    history = inputs()
    check(all(digest(PRIOR/p)==d for p,d in load(PRIOR/"archive.json").items()),"T24")
    if create:
        dump(R/"lock.json",dict(time=time.time_ns(),files=deps()))
        dump(R/"seeds.json",dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(N)]))
    lock = load(R/"lock.json")
    d = load(R/"seeds.json")
    ss = d["seeds"]
    check(lock["files"]==deps() and lock["time"]<d["time"],"lock")
    check(len(ss)==len(set(ss))==N and not set(ss).intersection(history["prior"]+history["fresh"]),"draw")
    return ss


def cases(seed):
    orders,scenarios = streams(seed)
    first,second = scenarios["again"]
    changes = {g:[first,(first[1]+g,DAYS+1,second[2])] for g in GAPS}
    check(first[2]!=second[2] and first[1]+max(GAPS)+WINDOW<=DAYS+1,"window")
    return orders,changes


def run_one(seed):
    orders,conditions = cases(seed)
    rows = {}
    for r in ROLES:
        for g,events in conditions.items():
            for arm in ARMS:
                if arm=="auto":
                    d = play(r,arm,orders,events)
                else:
                    d = intervene(r,arm,orders,events)
                check(not d["error"],d["error"])
                rows[f"{r}-{g}-{arm}"] = d
    return rows


def records(create=None):
    f = R/"streams.json.gz"
    p = R/"receipt.json"
    if create is not None:
        write(f,gzip.compress(json.dumps(create,separators=(",",":")).encode(),mtime=0))
        dump(p,dict(time=time.time_ns(),hash=digest(f)))
    v = load(p)
    check(digest(f)==v["hash"] and v["time"]>load(R/"seeds.json")["time"],"receipt")
    return json.loads(gzip.decompress(f.read_bytes()))


def run(jobs,create):
    ss = seeds(create)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_one,ss))
    check(records(rows if create else None)==rows,"replay")
    print(len(rows),"matched blocks",sum(map(len,rows)),"streams")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],default="rerun",nargs="?")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.jobs,args.action=="collect")
