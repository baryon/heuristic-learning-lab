"""Lock T18 evidence and deliver stage-specific information only."""
import argparse
import sys
import secrets
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
T17 = ROOT.parent/"synthesis"
sys.path.insert(0,str(T17))
sys.path.insert(0,str(ROOT))
import trial
from trial import ROLES,ORDERS,load,dump,check,read,digest,valid
from capture import DEPS,write
from reference import stages

GROUPS = (["failure.json"],["hypotheses.py","plan.json","stage1.md","claims.json"],["revised.py","review.md"])


def failed():
    cases,_ = stages()[-1]
    orders = trial.test_orders()["N2"]
    raw = load(trial.REC/"predictions.json")
    result = {}
    for r in ROLES:
        predicted = raw["2-0-N2-"+r]
        for i,t in enumerate(orders):
            y,p = read(t,"N2"),predicted[12*i:12*i+12]
            if p!=y:
                result[r] = dict(rows=[dict(tape=q,slots=a) for q,a in cases[(0,"N2",r)]],
                                 miss=dict(tape=t,slots=y,prediction=p))
                break
    return result


def evidence(r):
    d = load(R/r/"failure.json")
    return [(x["tape"],x["slots"]) for x in d["rows"]+[d["miss"]]]


def claims(r):
    p = R/r
    ns = trial.module(p/"hypotheses.py",trial.ALLOWED)
    tests = load(p/"plan.json")["tests"]
    check(len(tests)==2 and all(valid(t,8) for t in tests),r)
    data = {}
    for key in ("primary","rival"):
        fn = ns[key]
        cases = evidence(r)
        fit = sum(trial.prediction(fn_adapter(fn),None,t)==y for t,y in cases)
        data[key] = dict(fit=fit,tests=[trial.prediction(fn_adapter(fn),None,t) for t in tests])
    return data


def fn_adapter(fn):
    return lambda _,t:fn(t)


def files(i):
    paths = [R/r/n for r in ROLES for n in GROUPS[i]]
    if i==0:
        paths.extend([ROOT/p for p in ("brief.md","protocol.md","variants.py","stages.py")])
        paths.extend([T17/"archive.json",T17/"trial.py",T17/"legacy.py",T17/"record"/"setter"/"setting.py"])
        paths.extend(T17/"record"/r/"engine.py" for r in ROLES)
    if i==2:
        paths.append(ROOT/"runner.py")
    return {str(p.relative_to(ROOT.parent)):digest(p) for p in paths}


def verify(i):
    stamp = 0
    for j in range(i+1):
        lock = load(R/f"lock{j}.json")
        check(lock["time"]>stamp and lock["files"]==files(j),j)
        stamp = lock["time"]
    return stamp


def feedback(r):
    ts = load(R/r/"plan.json")["tests"]
    return [dict(tape=t,slots=read(t,"N2")) for t in ts]


def take(i,work):
    if i:
        verify(i-1)
    if i==0:
        for r,d in failed().items():
            dump(R/r/"failure.json",d)
    else:
        for r in ROLES:
            for n in GROUPS[i]:
                if n=="claims.json":
                    dump(R/r/n,claims(r))
                else:
                    write(R/r/n,(work/r/n).read_bytes())
    dump(R/f"lock{i}.json",dict(time=time.time_ns(),files=files(i)))
    if i==0:
        for r in ROLES:
            target = work/r
            target.mkdir(parents=True,exist_ok=True)
            for n in DEPS:
                (target/n).parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ROOT.parent/n,target/n)
            for p in (T17/"legacy.py",T17/"record"/r/"engine.py",R/r/"failure.json",ROOT/"brief.md"):
                shutil.copyfile(p,target/p.name)
            shutil.copyfile(T17/"brief.md",target/"original.md")
    elif i==1:
        for r in ROLES:
            f = R/r/"response.json"
            dump(f,feedback(r))
            shutil.copyfile(f,work/r/f.name)
        dump(R/"receipt.json",dict(time=time.time_ns(),hashes=[digest(R/r/"response.json") for r in ROLES]))
    else:
        from variants import EXTRA
        dump(R/"seeds.json",dict(time=time.time_ns(),lab=[secrets.randbits(63) for _ in range(6)],
             test={k:secrets.randbits(63) for k in trial.ALL+EXTRA}))


if __name__=="__main__":
    take(int(sys.argv[1]),Path(sys.argv[2]))
