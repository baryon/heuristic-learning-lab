"""Development control. Confirmation data influence only the promotion flag."""
from pathlib import Path
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import ROOT,policy,receipt,check,files,rows,run,save,load,brief,sha
from build import keep,diff


def summary(data):
    times = sorted(t for r in data for t in r["us"])
    cold = sorted(r["cold_us"] for r in data)
    peaks = [r["peak_kib"] for r in data]
    quant = lambda v,p: v[math.ceil(len(v)*p)-1] if v else 0
    errors = sum(r["status"] not in ("won","lost") or r["mode"]!="seccomp" for r in data)
    return dict(outcome=brief(data),errors=errors,peak_kib=max(peaks),missing_peak=peaks.count(0),
                p50_us=quant(times,.5),p95_us=quant(times,.95),cold50_us=quant(cold,.5),
                cold95_us=quant(cold,.95),seconds=sum(r["seconds"] for r in data),steps=sum(r["steps"] for r in data))


def passes(data):
    v = summary(data)
    return not (v["errors"] or v["missing_peak"]) and v["p95_us"]<=100000 and v["peak_kib"]<=131072


def flag(n):
    return ROOT/("v"+str(n))/"decision.json"


def progress(n):
    best = "v0"
    stale = 0
    for k in range(1,n+1):
        receipt("decision-v"+str(k))
        if load(flag(k))["promoted"]:
            best,stale = "v"+str(k),0
        else:
            stale += 1
    done = n>=6 or stale>=2 or (n>0 and brief(rows("train",best))["stress"][0]>=60)
    return best,done


def compare(n,parent):
    name = "v"+str(n)
    a,b = [rows("train",v) for v in (parent,name)]
    x,y = [rows("confirm"+str(n),v) for v in (parent,name)]
    return (brief(b)["stress"]>brief(a)["stress"] and brief(y)["stress"]>brief(x)["stress"]
            and brief(b)["standard"][0]>=brief(a)["standard"][0]-1
            and passes(b) and passes(y) and policy(name).stat().st_size+50000<=524288)


def attempt(n):
    name = "v"+str(n)
    parent,done = progress(n-1)
    check(not done,"stopped")
    receipt("plan-"+name)
    keep(ROOT/name/"changes.patch",diff(parent,name,policy(name).read_text()))
    receipt(name,[policy(name),ROOT/name/"changes.patch",ROOT/"revise.py"])
    run("train",[name])
    run("confirm"+str(n),[parent,name])
    verdict = dict(parent=parent,promoted=compare(n,parent))
    if not flag(n).exists():
        save(flag(n),verdict)
    check(load(flag(n))==verdict,"promotion")
    receipt("decision-"+name,[flag(n)])
    print(verdict,progress(n))


if __name__=="__main__":
    attempt(int(sys.argv[1]))
