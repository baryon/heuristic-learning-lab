"""Supplementary comparison with five forced T21 probes, retaining each author's inference."""
import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import (ROOT,R,check,load,dump,digest,inputs,pack,infer,heldout,observe,encode,orders)
from mechanism import probe


def design(create=False):
    p = R/"supplement.json"
    hashes = {n:digest(ROOT/n) for n in ("rotation.py","forced.py","supplement.md","runner.py")}
    if create:
        dump(p,dict(time=time.time_ns(),files=hashes))
    s = load(p)
    check(s["files"]==hashes,"supplement lock")
    return s["time"]


def requests():
    states,stamp = inputs()
    seq = list(map(probe,"01234"))
    req = {k:(r,rows+tuple((t,observe(t,c)) for t in seq),0)
           for k,(r,c,rows,b) in states.items() if b==60}
    return req,stamp


def run(jobs,create):
    check(design()<load(R/"seed.json")["time"],"draw")
    req,_ = requests()
    ts,_ = orders(load(R/"seed.json")["time"])
    first = load(R/"predictions.lock.json")["time"]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        phase = dict(zip(req,pool.map(infer,req.values()),strict=True))
        _,stamp = pack("fixed",phase,first,create)
        refs = {k:(k[0],encode(d["model"])) for k,d in phase.items() if d["status"]=="ok"}
        unique = dict.fromkeys(refs.values())
        predictions = dict(zip(unique,pool.map(heldout,((r,m,ts) for r,m in unique)),strict=True))
        pack("fixed_predictions",{k:predictions[v] for k,v in refs.items()},stamp,create)
        print("fixed",len(req),"cases",len(unique),"models",len(req)-len(refs),"infer errors")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["design","collect","rerun"],default="rerun",nargs="?")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    if args.action=="design":
        design(True)
    else:
        run(args.jobs,args.action=="collect")
