"""T17 runner. A complete stage is sealed before invoking the physical simulator."""
import argparse
import ast
import json
import sys
import time
import signal
import gzip
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from functools import lru_cache

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,REC,ROLES,check,load,dump,digest,verify,legacy
from world import KINDS as OLD, observe as previous

NEW = ("N1","N2","N3","N4")
ALL = NEW + OLD
REPS = 6
ORDERS = 192
ALLOWED = "itertools math collections functools operator statistics json heapq bisect legacy".split()


def module(path,allowed):
    tree = ast.parse(path.read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            check(all(v.name in allowed for v in node.names),path)
        if isinstance(node,ast.ImportFrom):
            check(not node.level and node.module in allowed,path)
    scope = {"__name__":path.stem}
    exec(compile(tree,str(path),"exec"),scope)
    return scope


@lru_cache(None)
def setter():
    s = module(REC/"setter"/"setting.py",[])
    check(tuple(s["KINDS"])==NEW,"hidden mechanisms")
    return s


def read(t,k):
    return setter()["observe"](t,k) if k in NEW else previous(t,k)


def valid(s,n):
    return isinstance(s,str) and len(s)==n and set(s)<=set("01234")


def verify_settings():
    result = {}
    for k in NEW:
        tapes = setter()["WITNESSES"][k]
        check(tapes and all(1<=len(t)<=8 and valid(t,len(t)) for t in tapes),k)
        rows = [(t,read(t,k)) for t in tapes]
        check(not legacy.survivors(rows),k)
        result[k] = rows
    family = [t for v in result.values() for t,y in v]
    for k in NEW:
        check(all(valid(read(t,k),len(t)) for t in family),k)
    return result


def lab_seeds():
    stamp = verify(2)
    meta = load(REC/"seeds.json")
    check(stamp<meta["time"] and len(set(meta["items"]))==REPS,"initial seeds")
    return meta["items"]


def draw(seed,size,n):
    rng = random.Random(seed)
    return ["".join(rng.choices("01234",k=size)) for _ in range(n)]


def inputs():
    data = {}
    for i,seed in enumerate(lab_seeds()):
        tapes = draw(seed,8,24)
        check(len(tapes)==24 and all(valid(t,8) for t in tapes),"log shape")
        for k in ALL:
            rows = [(t,read(t,k)) for t in tapes]
            for r in ROLES:
                data[(i,k,r)] = tuple(rows)
    return data


def encoded(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)


class TooSlow(BaseException):
    pass


def stop(*_):
    raise TooSlow()


def engine(r):
    file = REC/r/"engine.py"
    check(file.stat().st_size<=24000,file)
    return module(file,ALLOWED)


def prediction(fn,m,t):
    ans = fn(m,t)
    check(valid(ans,len(t)),"prediction")
    for i in range(1,len(t)):
        check(fn(m,t[:i])==ans[:i],"prefix")
    return ans


def infer(args):
    (i,k,r),rows = args
    signal.signal(signal.SIGALRM,stop)
    try:
        ns = engine(r)
        signal.setitimer(signal.ITIMER_REAL,12)
        try:
            proof,a,b,q = ns["infer"](rows)
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
        check(valid(q,8),"bad tape")
        check(proof is None or (isinstance(proof,(list,tuple)) and
              all(type(j) is int and j in range(len(rows)) for j in proof)),"bad proof")
        check(max(len(encoded(x).encode()) for x in (a,b))<=1024,"model size")
        a,b = json.loads(encoded(a)),json.loads(encoded(b))
        # Rehydrate both models using only their serialized description and the predictor.
        fn = engine(r)["predict"]
        def apply(model):
            return [prediction(fn,json.loads(encoded(model)),t) for t,_ in rows+((q,""),)]
        x,y = apply(a),apply(b)
        return dict(status="ok",test=q,proof=None if proof is None else list(proof),
                    primary=a,rival=b,x=x,y=y)
    except (Exception,TooSlow) as err:
        return dict(status=type(err).__name__+" "+str(err)[:100],test="01234012",
                    proof=None,primary=None,rival=None,x=[],y=[])


def heldout(args):
    r,model,tapes = args
    try:
        fn = engine(r)["predict"]
        return "".join(prediction(fn,json.loads(model),t) for t in tapes)
    except Exception as err:
        return "error "+type(err).__name__+" "+str(err)[:80]


def keep(name,data,create):
    path = REC/name
    if create:
        dump(path,data)
    check(load(path)==data,name)


def keys(cases):
    return [f"{i}-{k}-{r}" for i,k,r in cases]


def advance(cases,stage,answers):
    return {key:rows+((stage[label]["test"],answers[label]),)
            for (key,rows),label in zip(cases.items(),keys(cases),strict=True)}


def seal(stage,create):
    p = REC/f"phase{stage}.json"
    path = REC/f"commit{stage}.json"
    if create:
        dump(path,dict(time=time.time_ns(),hash=digest(p)))
    check(load(path)["hash"]==digest(p),path)


def test_orders():
    data = load(REC/"test.json")
    check(data["time"]>load(REC/"commit2.json")["time"],"test draw")
    out = {k:draw(data["seeds"][k],12,ORDERS) for k in ALL}
    check(all(len(ts)==ORDERS and all(valid(t,12) for t in ts) for ts in out.values()),"test shape")
    return out


def run(create,jobs):
    cases = inputs()
    tasks = {}
    keep("witnesses.json",{k:[list(z) for z in v] for k,v in verify_settings().items()},create)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for j in range(3):
            rows = dict(zip(keys(cases),pool.map(infer,cases.items()),strict=True))
            keep(f"phase{j}.json",rows,create)
            seal(j,create)
            print(j,len(rows),"sealed",sum(d["status"]!="ok" for d in rows.values()),"errors",flush=True)
            if j<2:
                ans = {label:read(rows[label]["test"],k)
                       for (_,k,_),label in zip(cases,keys(cases),strict=True)}
                keep(f"answers{j}.json",ans,create)
                receipt = REC/f"receipt{j}.json"
                if create:
                    dump(receipt,dict(time=time.time_ns(),hash=digest(REC/f"answers{j}.json")))
                check(load(receipt)["hash"]==digest(REC/f"answers{j}.json"),j)
                cases = advance(cases,rows,ans)
            for (_,k,r),label in zip(cases,keys(cases),strict=True):
                if rows[label]["status"]=="ok":
                    tasks[f"{j}-{label}"] = (r,k,encoded(rows[label]["primary"]))
        if create:
            invalid = json.loads(gzip.decompress((REC/"invalid.json.gz").read_bytes()))
            frozen = json.loads(invalid["record/test.json"])["seeds"]
            dump(REC/"test.json",dict(time=time.time_ns(),seeds=frozen))
        orders = test_orders()
        results = pool.map(heldout,((r,m,orders[k]) for r,k,m in tasks.values()))
        preds = dict(zip(tasks,results,strict=True))
        keep("predictions.json",preds,create)
        print(len(preds),"models",sum(not valid(p,ORDERS*12) for p in preds.values()),"prediction errors")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase",nargs="?",default="rerun",choices=("collect","rerun"))
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.phase=="collect",args.jobs)
