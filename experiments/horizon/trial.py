"""Seal each T20 decision before producing a read, then draw common orders."""
import argparse
import ast
import gzip
import json
import secrets
import signal
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from seal import R,ROLES,check,load,dump,digest,verify,write
from world import labs,orders
from audit import initial,tape,cap,advance,check_design

ALLOWED = ("math","itertools","collections","operator","functools")


def load_code(r):
    p = R/r/"plan.py"
    check(p.stat().st_size<=16000,p)
    tree = ast.parse(p.read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            check(all(v.name in ALLOWED for v in node.names),p)
        if isinstance(node,ast.ImportFrom):
            check(not node.level and node.module in ALLOWED,p)
    return compile(tree,str(p),"exec")


class Timeout(BaseException):
    pass


def limit(*args):
    raise Timeout()


def invoke(q):
    r,rows,h,b,m = q
    signal.signal(signal.SIGALRM,limit)
    try:
        code = load_code(r)
        scope = dict(__name__="plan")
        signal.setitimer(signal.ITIMER_REAL,2)
        try:
            exec(code,scope)
            a,w,s,t = scope["plan"](rows,h,b,m)
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
        check(cap(a) and type(s) is bool,"model or short flag")
        check(t=="" or tape(t,min(b,m)),"test length")
        if w is not None:
            u,v = w
            check(cap(u) and tape(v,h),"challenge format")
            w = [u,v]
        return dict(status="ok",primary=a,challenge=w,short=s,test=t)
    except (Exception,Timeout) as err:
        return dict(status=type(err).__name__+" "+str(err)[:120],primary=None,
                    challenge=None,short=None,test="")


def start():
    stamp = verify(1)
    seed = load(R/"seed.json")
    check(seed["time"]>stamp,"seed")
    groups,tries = labs(seed["seed"])
    check_design()
    return initial(groups),tries,seed["time"]


def package(name,values,stamp,create=False):
    p = R/(name+".json.gz")
    lock = R/(name+".lock.json")
    if create:
        raw = json.dumps(values,separators=(",",":"),ensure_ascii=False).encode()
        write(p,gzip.compress(raw,mtime=0))
        dump(lock,dict(hash=digest(p),time=time.time_ns()))
    d = load(lock)
    check(stamp<d["time"] and digest(p)==d["hash"],name)
    data = json.loads(gzip.decompress(p.read_bytes()))
    if values is not None:
        check(values==data,name)
    return data,d["time"]


def scoring(stamp,create=False):
    p = R/"orders.json"
    if create:
        dump(p,dict(time=time.time_ns(),seed=secrets.randbits(63)))
    d = load(p)
    check(d["time"]>stamp,"orders")
    return orders(d["seed"])


def requests(active):
    return {key:(r,rows,h,b,m) for key,(r,c,rows,h,b,m,live) in active.items()}


def run(create,jobs):
    active,tries,stamp = start()
    print("sampled batches",tries,flush=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        j = 0
        while active:
            req = requests(active)
            distinct = dict.fromkeys(req.values())
            out = dict(zip(distinct,pool.map(invoke,distinct),strict=True))
            stage = {key:out[q] for key,q in req.items()}
            _,stamp = package(f"plan{j}",stage,stamp,create)
            print(j,len(stage),"decisions",len(out),"distinct",
                  sum(x["status"]!="ok" for x in stage.values()),"errors",flush=True)
            answers,active = advance(active,stage)
            _,stamp = package(f"reply{j}",answers,stamp,create)
            j += 1
    scoring(stamp,create)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",nargs="?",default="rerun",choices=["collect","rerun"])
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
