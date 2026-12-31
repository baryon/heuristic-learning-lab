"""T22 development and score replay with frozen author modules."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import cache
import gzip
import json
import sys
import time
import signal
import secrets
from pathlib import Path
from random import Random

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stages import (R,ROOT,PREV,ROLES,TOOLS,OLD,MAIN,COMBO,OTHER,GROUPS,KINDS,TARGET,
                    read,verify,tape,load,dump,digest,write,check,failure,claims,feedback,
                    module,prediction,FOCUS)
from world import labs,stress,draw
from mechanism import ALL,NONE

N = 3
BUDGETS = (16,60)


@cache
def observe(t,k):
    return read(t,k)


def inputs():
    check(all(digest(PREV/n)==v for n,v in load(PREV/"archive.json").items()),"T21")
    stamp = verify(2)
    receipt = load(R/"receipt.json")
    check(load(R/"lock1.json")["time"]<receipt["time"]<stamp,"feedback")
    original = failure()
    for j,r in enumerate(ROLES):
        p = R/r
        check(load(p/"failure.json")==original[r] and load(p/"claims.json")==claims(r),r)
        check(load(p/"response.json")==feedback(r) and digest(p/"response.json")==receipt["items"][j],r)
        check((p/"skill.py").stat().st_size<=24000,r)
    seed = load(R/"seed.json")
    check(seed["time"]>stamp,"lab")
    groups,_ = labs(seed["seed"])
    check(len(set(KINDS))==46,"settings")
    states = {}
    for i,d in enumerate(groups[:N]):
        for k in KINDS:
            rows = tuple((t,observe(t,k)) for t,_ in d[0])
            check(len(rows)==24 and all(len(t)==len(y)==8 for t,y in rows),"shape")
            for b in BUDGETS:
                for r in ROLES:
                    states[f"{r}-{i}-{k}-{b}"] = (r,k,rows,b)
    return states,seed["time"]


def encode(model):
    return json.dumps(model,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)


class Timeout(BaseException):
    pass


def stop(*_):
    raise Timeout()


def code(r):
    return module(R/r/"skill.py")


def infer(q):
    r,rows,b = q
    signal.signal(signal.SIGALRM,stop)
    try:
        signal.setitimer(signal.ITIMER_REAL,2)
        try:
            reject,m,certain,t = code(r)["infer"](rows,b)
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
        check(type(reject) is type(certain) is bool,"status")
        check(t=="" or tape(t,min(b,12)),"test")
        raw = encode(m)
        check(len(raw.encode())<=1024,"size")
        fn = code(r)["predict"]
        past = [prediction(lambda z:fn(json.loads(raw),z),v) for v,y in rows]
        return dict(status="ok",reject=reject,model=json.loads(raw),certain=certain,test=t,past=past)
    except (Exception,Timeout) as e:
        return dict(status=type(e).__name__+" "+str(e)[:90],reject=None,model=None,
                    certain=None,test="",past=[])


def heldout(q):
    r,raw,tapes = q
    try:
        fn = code(r)["predict"]
        return "".join(prediction(lambda z:fn(json.loads(raw),z),v) for v in tapes)
    except Exception as e:
        return "error "+type(e).__name__+" "+str(e)[:100]


def pack(name,values,stamp,create=False):
    p = R/(name+".json.gz")
    lock = R/(name+".lock.json")
    if create:
        write(p,gzip.compress(json.dumps(values,separators=(",",":")).encode(),mtime=0))
        dump(lock,dict(time=time.time_ns(),hash=digest(p)))
    d = load(lock)
    check(stamp<d["time"] and digest(p)==d["hash"],name)
    result = json.loads(gzip.decompress(p.read_bytes()))
    if values is not None:
        check(values==result,name)
    return result,d["time"]


def requests(states):
    return {key:(r,rows,b) for key,(r,k,rows,b) in states.items()}


def advance(states,stage):
    replies,nxt = {},{}
    for key,(r,k,rows,b) in states.items():
        t = stage[key]["test"]
        if not t:
            continue
        check(tape(t,min(b,12)),key)
        replies[key] = y = observe(t,k)
        nxt[key] = (r,k,rows+((t,y),),b-len(t))
    return replies,nxt


def orders(stamp,create=False):
    p = R/"orders.json"
    if create:
        dump(p,dict(time=time.time_ns(),seed=secrets.randbits(63)))
    d = load(p)
    check(stamp<d["time"],"orders")
    ts = draw(Random(d["seed"]),512,12)+sum([stress(c,12) for c in range(1,6)],[])
    check(len(ts)==612 and all(tape(t) and len(t)==12 for t in ts) and tuple(ts[-20:])==FOCUS,"order shape")
    return ts,d["time"]


def run(jobs,create):
    states,stamp = inputs()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        cache_by_input = {}
        j = 0
        final = {}
        while states:
            req = requests(states)
            fresh = dict.fromkeys(q for q in req.values() if q not in cache_by_input)
            cache_by_input.update(zip(fresh,pool.map(infer,fresh),strict=True))
            stage = {k:cache_by_input[q] for k,q in req.items()}
            _,stamp = pack(f"phase{j}",stage,stamp,create)
            print(j,len(stage),"decisions",len(fresh),"new calls",
                  sum(x["status"]!="ok" for x in stage.values()),"errors",flush=True)
            for key,d in stage.items():
                if not d["test"] and d["status"]=="ok":
                    final[key] = (key[0],encode(d["model"]))
            answers,states = advance(states,stage)
            _,stamp = pack(f"answers{j}",answers,stamp,create)
            j += 1
        ts,stamp = orders(stamp,create)
        unique = dict.fromkeys(final.values())
        pred = dict(zip(unique,pool.map(heldout,((r,m,ts) for r,m in unique)),strict=True))
        pack("predictions",{k:pred[v] for k,v in final.items()},stamp,create)
        print(len(pred),"models",sum(not tape(s,len(ts)*12) or len(s)!=len(ts)*12
                                       for s in pred.values()),"errors",flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",nargs="?",choices=["rerun","collect"],default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.jobs,args.action=="collect")
