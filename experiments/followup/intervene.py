"""T24. Intervene on the inspection target while holding the calendar fixed."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import secrets
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
REC = HERE/"record"
PREV = HERE.parent/"patrol"
sys.path.insert(0,str(PREV))
from trial import (ROLES,play,seeds,records,read,truth,program,valid,encode,expired,
                   STATES,DAYS,BUDGET,streams,KINDS,check,load,write,dump,digest)

N_NEW = 160
ARMS = ("periodic","plan","focus","auto")


def deps():
    return {"protocol.md":digest(HERE/"protocol.md"),"intervene.py":digest(HERE/"intervene.py"),
            "patrol":digest(PREV/"archive.json")}


def inputs(create=False):
    prior = seeds()
    check(all(digest(PREV/n)==v for n,v in load(PREV/"archive.json").items()),"T23 archive")
    lock = REC/"lock.json"
    draw = REC/"seeds.json"
    if create:
        dump(lock,dict(time=time.time_ns(),files=deps()))
        dump(draw,dict(time=time.time_ns(),items=[secrets.randbits(63) for _ in range(N_NEW)]))
    d = load(lock)
    meta = load(draw)
    fresh = meta["items"]
    check(meta["time"]>d["time"] and d["files"]==deps(),"order")
    check(len(fresh)==len(set(fresh))==N_NEW and not set(prior)&set(fresh),"seed reuse")
    return dict(prior=prior,fresh=fresh)


def targeted(x):
    return x*6+str((int(x)+1)%5)*5+x


def intervene(role,arm,orders,events):
    # The shadow sees normal observations only. No future order enters its choice.
    ns = {"__name__":"monitor"}
    twin = {"__name__":"monitor"}
    exec(program(role),ns)
    exec(program(role),twin)
    remaining = BUDGET
    visible = encode(ns["start"](DAYS,remaining))
    shadow = encode(twin["start"](DAYS,remaining))
    current = ""
    history,checks,miss = "",{},[]
    for day,t in enumerate(orders,1):
        actual = truth(events,day)
        y = read(t,actual)
        if read(t,current)!=y:
            miss.append(day)
        baseline = (day,remaining,t,read(t,""))
        q = twin["choose"](json.loads(shadow),*baseline)
        check(q=="" or (valid(q) and remaining>0),"twin")
        z,_ = twin["update"](json.loads(shadow),*baseline,q,read(q,""))
        shadow = encode(z)
        if q and current and arm=="focus":
            q = targeted(current)
        a = read(q,actual)
        z,current = ns["update"](json.loads(visible),day,remaining,t,y,q,a)
        visible = encode(z)
        check(current in STATES,"state")
        if q:
            checks[str(day)] = [q,a]
            remaining -= 1
        history += current or "-"
    return dict(states=history,checks=checks,miss=miss,error="")


def paths(seed):
    orders,scenarios = streams(seed)
    out = {}
    for name,events in scenarios.items():
        for r in ROLES:
            for arm in ARMS:
                if arm in ("periodic","auto"):
                    d = play(r,arm,orders,events)
                else:
                    signal.signal(signal.SIGALRM,expired)
                    signal.setitimer(signal.ITIMER_REAL,2)
                    try:
                        d = intervene(r,arm,orders,events)
                    finally:
                        signal.setitimer(signal.ITIMER_REAL,0)
                check(not d["error"],d["error"])
                out[f"{name}-{r}-{arm}"] = d
    return out


def archive(name,data=None):
    p = REC/(name+".json.gz")
    stamp = REC/(name+".lock.json")
    if data is not None:
        write(p,gzip.compress(json.dumps(data,separators=(",",":")).encode(),mtime=0))
        dump(stamp,dict(time=time.time_ns(),hash=digest(p)))
    d = load(stamp)
    check(digest(p)==d["hash"] and d["time"]>load(REC/"seeds.json")["time"],name)
    return json.loads(gzip.decompress(p.read_bytes()))


def verify_old(rows):
    for actual,prior in zip(rows,records(),strict=True):
        check(all(actual[k]==prior[k] for k in actual if k in prior),"T23 matched")


def run(create,jobs):
    groups = inputs(create)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for name,group in groups.items():
            data = list(pool.map(paths,group))
            if name=="prior":
                verify_old(data)
            check(archive(name,data if create else None)==data,name)
            print(name,len(data),"paired blocks",sum(map(len,data)),"streams")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
