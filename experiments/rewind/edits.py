"""Exploratory minimum overrides on the residual cases. Verify witnesses in a real worker."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import dossier,task,runtime,read
from features import keys


def minimum(k,p):
    module=runtime.load_task(task(k))
    counts=[]
    path=[]
    def search(g,remaining):
        counts[-1]+=1
        if g.status!="playing":
            return g.status=="won"
        t=len(path)
        advice=min(keys(k,g,t))[2]
        for u in [advice]+[a for a in range(module.ACTIONS) if a!=advice and remaining]:
            child=deepcopy(g)
            child.step(u)
            path.append([advice,u])
            if search(child,remaining-int(u!=advice)):
                return True
            path.pop()
        return False
    for b in range(11):
        counts.append(0)
        if search(module.Game(p.copy()),b):
            break
    else:
        raise AssertionError("no solution")
    g=module.Game(p.copy())
    w=runtime.Worker(task(k)/"baseline.py",len(g.image()))
    try:
        assert w.receive()==b"seccomp"
        for advice,u in path:
            answer,_=w.decide(g.image())
            assert answer==advice
            g.step(u)
    finally:
        w.close()
    assert g.status=="won"
    edits=[t for t,(a,u) in enumerate(path) if a!=u]
    assert len(edits)==b and b>1
    return dict(minimum=b,edits=edits,path=path,visited_by_cap=counts,score=g.score)


def compute():
    results={}
    rows=read(HERE/"probe.json")["rows"]
    for r in rows:
        if not r["solvable"] or r["steps"]:
            continue
        n,i=r["name"],r["id"]
        p=dossier(n)["ledger.json"][str(i)]["body"]["b"]
        results[f"{n}-{i}"]=minimum(n[0],p)
    for k,rows in read(HERE/"preflight-followup/summary.json").items():
        cases=read(HERE/f"checks/{k}.json")
        for r in rows:
            if not r["wins"]:
                i=r["index"]
                results[f"pre-{k}-{i}"]=minimum(k,cases[i]["params"])
    return results


if __name__=="__main__":
    dest=HERE/"edits.json"
    data=compute()
    if "--write" in sys.argv:
        runtime.dump(dest,data)
    assert read(dest)==data
    print(Counter((n.split("-")[1] if n.startswith("pre-") else "dev",v["minimum"]) for n,v in data.items()))
