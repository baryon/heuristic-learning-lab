"""Compare programs on common openings, retaining zero-score failures."""
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import check


def by(data,mode):
    return [r for r in data if r["variant"]==mode]


def compare_runs(a,b,interval=False):
    out = {}
    for mode in ("stress","standard"):
        left,right = by(a,mode),by(b,mode)
        n = len(left)
        check(n==len(right),"pair count")
        if not n:
            continue
        delta = [(q["status"]=="won")-(p["status"]=="won") for p,q in zip(left,right)]
        row = dict(n=n,gains=delta.count(1),losses=delta.count(-1),net=sum(delta),pp=sum(delta)*100/n,
                   changed=sum(p["actions"]!=q["actions"] for p,q in zip(left,right)),
                   points=sum(q["score"]-p["score"] for p,q in zip(left,right))/n)
        if interval:
            rng = random.Random(3601)
            dist = sorted(sum(rng.choices(delta,k=n)) for _ in range(10000))
            row["ci95_pp"] = [dist[k]*100/n for k in (249,9749)]
        out[mode] = row
    return out
