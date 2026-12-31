"""Matched T18 re-evaluation of two T17 programs and their blind revisions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stages import (ROOT,R,ROLES,ORDERS,load,dump,write,digest,trial,check,valid,
                    verify,failed,claims,feedback)
from variants import EXTRA,variant

KINDS = trial.ALL + EXTRA
CONTROLS = tuple(k for k in trial.ALL if k!="N2")
VERSIONS = ("B0","B1","C0","C1")
SIZE = trial.REPS
BASE_ENGINE = trial.engine


def engine(code):
    r,v = code
    if v=="0":
        return BASE_ENGINE(r)
    p = R/r/"revised.py"
    check(v=="1" and p.stat().st_size<=30000,p)
    return trial.module(p,trial.ALLOWED)


def read(t,k):
    return variant(t,k) if k in EXTRA else trial.read(t,k)


def inputs():
    timestamp = verify(2)
    receipt = load(R/"receipt.json")
    check(load(R/"lock1.json")["time"]<receipt["time"]<timestamp,"feedback")
    initial = failed()
    for i,r in enumerate(ROLES):
        p = R/r
        check(load(p/"failure.json")==initial[r],"example")
        check(claims(r)==load(p/"claims.json"),"claims")
        check(receipt["hashes"][i]==digest(p/"response.json"),"readings hash")
        check(feedback(r)==load(p/"response.json"),"readings")
    data = load(R/"seeds.json")
    lab = data["lab"]
    test = data["test"]
    check(data["time"]>timestamp and len(set(lab))==SIZE and len(lab)==SIZE,"draw")
    check(len(set(test.values()))==len(KINDS) and set(test)==set(KINDS),"test")
    check(not (set(lab)&set(trial.lab_seeds())),"training reuse")
    check(not (set(test.values())&set(load(trial.REC/"test.json")["seeds"].values())),"order reuse")
    cases = {}
    for i,seed in enumerate(lab):
        tapes = trial.draw(seed,8,24)
        check(len(tapes)==24 and all(valid(t,8) for t in tapes),"lab shape")
        for k in KINDS:
            obs = tuple((t,read(t,k)) for t in tapes)
            for code in VERSIONS:
                cases[(i,k,code)] = obs
    orders = {k:trial.draw(test[k],12,ORDERS) for k in KINDS}
    check(all(len(v)==ORDERS and all(valid(t,12) for t in v) for v in orders.values()),"test shape")
    return cases,orders


def infer(args):
    d = trial.infer(args)
    proof = d["proof"]
    rows = args[1]
    d["valid_proof"] = bool(proof) and not trial.legacy.survivors([rows[j] for j in proof])
    return d


def path(name):
    return R/(name+".json.gz")


def result(name):
    return json.loads(gzip.decompress(path(name).read_bytes()))


def save(name,d,create):
    p = path(name)
    if create:
        write(p,gzip.compress(json.dumps(d,ensure_ascii=False,separators=(",",":")).encode(),mtime=0))
        dump(R/(name+".lock.json"),dict(time=time.time_ns(),hash=digest(p)))
    check(digest(p)==load(R/(name+".lock.json"))["hash"] and result(name)==d,name)


def initialize():
    # Adapt only the source loader in the worker. The invocation and time budget stay unchanged.
    trial.engine = engine


def run(create,jobs):
    cases,orders = inputs()
    with ProcessPoolExecutor(max_workers=jobs,initializer=initialize) as pool:
        tasks = {}
        for j in range(3):
            stage = dict(zip(trial.keys(cases),pool.map(infer,cases.items()),strict=True))
            save(f"phase{j}",stage,create)
            print(j,len(stage),sum(d["status"]!="ok" for d in stage.values()),"errors",flush=True)
            if j<2:
                ans = {label:read(stage[label]["test"],k)
                       for (_,k,_),label in zip(cases,trial.keys(cases),strict=True)}
                save(f"answers{j}",ans,create)
                cases = trial.advance(cases,stage,ans)
            for (_,k,code),label in zip(cases,trial.keys(cases),strict=True):
                if stage[label]["status"]=="ok":
                    tasks[f"{j}-{label}"] = (code,k,trial.encoded(stage[label]["primary"]))
        values = pool.map(trial.heldout,((r,m,orders[k]) for r,k,m in tasks.values()))
        preds = dict(zip(tasks,values,strict=True))
        save("predictions",preds,create)
        print(len(preds),"model records",sum(not valid(p,12*ORDERS) for p in preds.values()),"errors")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=["collect","rerun"],default="rerun",nargs="?")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.stage=="collect",args.jobs)
