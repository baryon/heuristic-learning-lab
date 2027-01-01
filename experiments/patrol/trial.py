"""Replay blinded monitors. A stream is a fresh module with serialized memory."""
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
from seal import R,ROOT,ROLES,load,dump,check,verify,digest,write
from world import DAYS,BUDGET,N,KINDS,TOOLS,STATES,streams,truth,read,fixed,on_error

ARMS = ("auto","periodic","wait")
ALLOW = "itertools functools math collections operator json bisect".split()


def seeds():
    stamp = verify(1)
    d = load(R/"seeds.json")
    check(stamp<d["time"] and len(d["seeds"])==len(set(d["seeds"]))==N,"draw")
    return d["seeds"]


@cache
def program(role):
    p = R/role/"monitor.py"
    check(p.stat().st_size<=20000,p)
    tree = ast.parse(p.read_bytes())
    for x in ast.walk(tree):
        if isinstance(x,ast.Import):
            check(all(t.name in ALLOW for t in x.names),p)
        if isinstance(x,ast.ImportFrom):
            check(not x.level and x.module in ALLOW,p)
    return compile(tree,str(p),"exec")


def encode(m):
    raw = json.dumps(m,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    check(len(raw.encode())<=4096,"memory")
    return raw


class Timeout(BaseException):
    pass


def expired(*args):
    raise Timeout()


def valid(t):
    return isinstance(t,str) and len(t)==12 and set(t)<=set(TOOLS)


def play(role,arm,orders,events):
    picks = {}
    decisions = ""
    mistakes = []
    current = ""
    error = ""
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,2)
    try:
        if arm!="error":
            ns = dict(__name__="monitor")
            exec(program(role),ns)
            remaining = 0 if arm=="wait" else BUDGET
            memory = encode(ns["start"](DAYS,remaining))
        for day,t in enumerate(orders,1):
            actual = truth(events,day)
            y = read(t,actual)
            if y!=read(t,current):
                mistakes.append(day)
            if arm=="error":
                current = on_error(current,t,y)
            else:
                args = (day,remaining,t,y)
                if arm=="auto":
                    q = ns["choose"](json.loads(memory),*args)
                elif arm=="periodic":
                    q = fixed(day)
                else:
                    q = ""
                check(q=="" or (valid(q) and remaining>0),"invalid action")
                answer = read(q,actual) if q else ""
                if q:
                    picks[str(day)] = [q,answer]
                new,current = ns["update"](json.loads(memory),*args,q,answer)
                memory = encode(new)
                remaining -= bool(q)
            check(current in STATES,"invalid state")
            decisions += current or "-"
    except (Exception,Timeout) as e:
        error = type(e).__name__+" "+str(e)[:120]
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
    return dict(states=decisions.ljust(DAYS,"?"),checks=picks,miss=mistakes,error=error)


def paths(seed):
    orders,scenarios = streams(seed)
    data = {}
    for k,events in scenarios.items():
        for r in ROLES:
            for arm in ARMS:
                data[f"{k}-{r}-{arm}"] = play(r,arm,orders,events)
        data[k+"-base-error"] = play(None,"error",orders,events)
    return data


def records(create=None):
    file = R/"streams.json.gz"
    p = R/"receipt.json"
    if create is not None:
        write(file,gzip.compress(json.dumps(create,separators=(",",":")).encode(),mtime=0))
        dump(p,dict(time=time.time_ns(),hash=digest(file)))
    d = load(p)
    check(load(R/"seeds.json")["time"]<d["time"] and d["hash"]==digest(file),"receipt")
    return json.loads(gzip.decompress(file.read_bytes()))


def run(create,jobs):
    items = seeds()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(paths,items))
    prev = records(rows if create else None)
    check(rows==prev,"replay differs")
    errors = [v["error"] for row in rows for v in row.values() if v["error"]]
    print(len(rows),"paired blocks",sum(map(len,rows)),"streams",len(errors),"errors",errors[:3])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],default="rerun",nargs="?")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
