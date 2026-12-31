"""Independent finite-library controls and checks of the submitted witnesses."""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (REC,NEW,OLD,ALL,REPS,ORDERS,ROLES,legacy,inputs,test_orders,keys,
                   verify_settings,advance,seal,valid,digest,verify,read,check,load,keep)


def stages():
    cases = inputs()
    stamp = load(REC/"seeds.json")["time"]
    snapshots = []
    keep("witnesses.json",{k:[list(z) for z in v] for k,v in verify_settings().items()},False)
    for j in range(3):
        seal(j,False)
        c = load(REC/f"commit{j}.json")
        check(c["time"]>stamp,"commit order")
        stamp = c["time"]
        decisions = load(REC/f"phase{j}.json")
        check(keys(cases)==list(decisions),"order")
        snapshots.append((cases,decisions))
        if j<2:
            receipt = load(REC/f"receipt{j}.json")
            file = REC/f"answers{j}.json"
            check(receipt["time"]>stamp and receipt["hash"]==digest(file),"receipt order")
            stamp = receipt["time"]
            ans = load(file)
            for (_,k,r),label in zip(cases,keys(cases),strict=True):
                check(ans[label]==read(decisions[label]["test"],k),"wrong reply")
            cases = advance(cases,decisions,ans)
    return snapshots


def optimum(test):
    # Early exit only if even perfect predictions on the remainder cannot beat best.
    best,index = -1,None
    for m in range(legacy.COUNT):
        correct = 0
        for j,(t,y) in enumerate(test):
            correct += legacy.read(m,t)==y
            if correct+len(test)-1-j<=best:
                break
        if correct>best:
            best,index = correct,m
        if best==len(test):
            break
    return dict(correct=best,index=index)


def fit_record(rows,ids):
    if ids:
        return ids[0],sum(len(y) for t,y in rows)
    best,index = -1,None
    for m in range(legacy.COUNT):
        correct = 0
        for j,(t,y) in enumerate(rows):
            a = legacy.read(m,t)
            correct += sum(x==v for x,v in zip(a,y,strict=True))
            if correct+8*(len(rows)-1-j)<=best:
                break
        if correct>best:
            best,index = correct,m
    return index,best


def baseline(args):
    rows,proof,test,need_fit = args
    ids = legacy.survivors(rows)
    valid_proof = False
    if proof is not None and len(proof)>0 and not ids:
        witness = tuple(rows[i] for i in proof)
        valid_proof = not legacy.survivors(witness)
    out = dict(remaining=len(ids),valid_proof=valid_proof)
    if need_fit:
        m,hits = fit_record(rows,ids)
        out.update(index=m,fit=hits,correct=sum(legacy.read(m,t)==y for t,y in test))
    return out


def references(snapshots,jobs):
    orders = test_orders()
    tests = {k:[(t,read(t,k)) for t in orders[k]] for k in ALL}
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        oracle = dict(zip(ALL,pool.map(optimum,tests.values()),strict=True))
        tasks,link = {},{}
        for j,(cases,models) in enumerate(snapshots):
            for (_,k,_),label in zip(cases,keys(cases),strict=True):
                rows = cases[tuple_key(label)]
                proof = models[label]["proof"]
                key = (k,rows,tuple(proof) if proof is not None else None)
                link[f"{j}-{label}"] = key
                tasks[key] = rows,proof,tests[k],j==2
        done = dict(zip(tasks,pool.map(baseline,tasks.values()),strict=True))
    return dict(oracle=oracle,prior={label:done[k] for label,k in link.items()})


def tuple_key(label):
    i,k,r = label.split("-")
    return int(i),k,r


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=8)
    cli.add_argument("--collect",action="store_true")
    args = cli.parse_args()
    result = references(stages(),args.jobs)
    keep("reference.json",result,args.collect)
    print("Oracle, certificates and fitted controls verified",result["oracle"])
