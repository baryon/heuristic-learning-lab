"""Paired synthetic futures for visible states. This code never loads a judge."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import ROOT,BASE,rows,save,load,receipt,check,brief
import policy as base

OUT = ROOT/"counterfactual.json"


def order(rng,peak):
    v = rng.randrange(7)
    q = rng.randrange(1,4)
    return [peak if v>=5 else v,q,2+q+rng.randrange(3)]


def targets():
    data = rows("train","g0")
    for i,r in enumerate(data[:80]):
        for s,a in zip(r["visible"][:8],r["actions"]):
            if a<4:
                continue
            alt = [(g-1.2*(sum(s["water"])-sum(w)),-b)
                   for b,w,c,g in base.choices(s["water"],s["count"],s["orders"][:2],s["routes"]) if b<4]
            if alt:
                yield i,s,[a,-max(alt)[1]]
                break


def apply(w,c,p,roads,pair,a):
    if a>=4:
        w[a-4] = min(w[a-4]+1,7)
        return p
    v,q,g = pair[a//2]
    source = roads[v][a%2]
    w[source] -= q+a%2
    check(w[source]>=0,"illegal")
    p += g+7*(c[v]==1)
    c[v] = min(c[v]+1,2)
    return min(p,100)


def simulate(s,a,future):
    w,c,p = s["water"].copy(),s["count"].copy(),s["points"]
    start = s["day"]
    orders = s["orders"]+future
    peaks = [s["hot"][d//4] for d in range(start,12)]
    for j in range(12-start):
        today = orders[2*j:2*j+2]
        if j:
            a,_ = base.plan(w,c,p,s["routes"],today,orders[2*j+2:2*j+4],peaks[j+2:])
        p = apply(w,c,p,s["routes"],today,a)
    return p


def pair(item):
    i,s,actions = item
    rng = random.Random(360000+i)
    scores = []
    for _ in range(64):
        future = [order(rng,s["hot"][d//4]) for d in range(s["day"]+2,12) for _ in range(2)]
        scores.append([simulate(s,a,future) for a in actions])
    return dict(index=i,day=s["day"],actions=actions,scores=scores)


def run(record):
    examples = list(targets())
    check(len(examples)==38,"prefixes")
    with ProcessPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(pair,examples))
    if record:
        save(OUT,results)
        receipt("probe",[OUT,ROOT/"probe.py"])
    check(load(OUT)==results,"simulation changed")
    scores = [p for x in results for p in x["scores"]]
    print("prefixes",len(results),"pairs",len(scores),"wins",[sum(p[k]>=81 for p in scores) for k in (0,1)],
          "sums",[sum(p[k] for p in scores) for k in (0,1)])
    for i in [0,17,29]:
        for r in results:
            if r["index"]==i:
                print(i,r["actions"],[sum(p[k]>=81 for p in r["scores"]) for k in (0,1)])


if __name__=="__main__":
    run("--record" in sys.argv)
