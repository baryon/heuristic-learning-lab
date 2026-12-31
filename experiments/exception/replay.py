"""Verify the T20 exchange, rerun both authors, and replay each exception."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE/"record"
T20 = HERE.parent/"horizon"
sys.path[:0] = [str(HERE),str(T20)]
from mechanism import SETTINGS,PROBE,NONE,ALL,read,update
from trial import start,package,scoring,invoke,requests
from audit import advance
from seal import ROLES,digest,check,load,dump
from world import N


def deps():
    named = [HERE/p for p in ("protocol.md","mechanism.py","replay.py","score.py")]
    return {str(p.relative_to(HERE.parent)):digest(p) for p in named+[T20/"archive.json"]}


def lock(create=False):
    p = REC/"lock.json"
    check(all(digest(T20/n)==v for n,v in load(T20/"archive.json").items()),"T20")
    if create:
        dump(p,dict(time=time.time_ns(),files=deps()))
    claim = load(p)
    check(claim["files"]==deps(),"lock")
    return claim["time"]


def source():
    states,_,stamp = start()
    summary = []
    for j in range(2):
        decisions,stamp = package(f"plan{j}",None,stamp)
        check(list(decisions)==list(states),j)
        summary.append((states,decisions))
        responses,states = advance(states,decisions)
        _,stamp = package(f"reply{j}",responses,stamp)
    check(not states,"T20 stopped")
    return summary,scoring(stamp)[12]["random"]


def run(create,jobs):
    stamp = lock(create)
    summary,_ = source()
    expected = {}
    index = {}
    for j,(states,decisions) in enumerate(summary):
        req = requests(states)
        for r in ROLES:
            for i in range(N):
                for c in (0,5):
                    key = f"{r}-{i}-{c}-12-16-12"
                    q = req[key]
                    check(expected.setdefault(q,decisions[key])==decisions[key],key)
                    index[f"{j}-{key}"] = q
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        actual = dict(zip(expected,pool.map(invoke,expected),strict=True))
    check(actual==expected,"rerun")
    out = {k:actual[q] for k,q in index.items()}
    p = REC/"decisions.json"
    if create:
        dump(p,out)
        dump(REC/"receipt.json",dict(time=time.time_ns(),hash=digest(p)))
    check(load(p)==out,"decisions")
    print(len(out),"prior records",len(actual),"unique calls")
    traces()


def traces():
    stamp = lock()
    receipt = load(REC/"receipt.json")
    p = REC/"decisions.json"
    check(receipt["time"]>stamp and receipt["hash"]==digest(p),"receipt")
    calls = load(p)
    summary,orders = source()
    traces = {}
    for r in ROLES:
        for i in range(N):
            for actual in SETTINGS:
                key = f"{r}-{i}-0-12-16-12"
                initial = summary[0][0][key][2]
                # All seven settings must have the identical visible history.
                check(all(read(t,actual)==a for t,a in initial),"initial")
                first = calls["0-"+key]
                check(first==summary[0][1][key] and first["test"]==PROBE,key)
                y = read(PROBE,actual)
                alias = 5 if y==read(PROBE,ALL) else 0
                key = f"{r}-{i}-{alias}-12-16-12"
                check(calls["0-"+key]==first and first==summary[0][1][key],key)
                end = calls["1-"+key]
                state = summary[1][0][key]
                check(state[2]==initial+((PROBE,y),) and state[3:6]==(12,4,12),"reply")
                check(end==summary[1][1][key] and end["status"]=="ok" and not end["test"],key)
                check(end["primary"]==alias and end["challenge"] is None,"old assertion")
                pred = ALL if alias else NONE
                row = dict(test=PROBE,answer=y,pred=pred,live=list(update(SETTINGS,PROBE,y)))
                check(row==traces.setdefault(actual,row),"identical outcomes")
    return traces,orders


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",nargs="?",default="rerun",choices=["collect","rerun"])
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.action=="collect",args.jobs)
