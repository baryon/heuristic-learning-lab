"""Independent audit of minimum edit counts by Bellman recursion over all reachable states."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab
import oracle


def audit(k):
    m=lab.module(k)
    worker=lab.runtime.Worker(lab.task(k)/"baseline.py",3*m.info["width"]*m.info["height"])
    queries=0
    inf=float("inf")
    def best(g):
        nonlocal queries
        if g.status!="playing":
            return 0 if g.status=="won" else inf
        frame=g.image()
        if frame not in memo:
            queries+=1
            a,_=worker.decide(frame)
            value=inf
            for u in range(m.ACTIONS):
                after=deepcopy(g)
                after.step(u)
                value=min(value,(a!=u)+best(after))
            memo[frame]=value
        return memo[frame]
    counts=Counter()
    try:
        assert worker.receive()==b"seccomp"
        for y in oracle.labels(k):
            # In all three tasks the RGB frame identifies time and the complete
            # decision state. Never merge between different starting scenes.
            memo={}
            value=best(m.Game(y["params"].copy()))
            counts[value]+=1
            assert value==(y["minimum"] or inf),y["id"]
            if value!=inf:
                demo=y["demo"]
                edits=[[t,u] for t,(u,(_,a,_)) in enumerate(zip(demo["actual"],demo["tape"],strict=True)) if u!=a]
                assert edits==y["edits"] and len(edits)==value and demo["status"]=="won"
        examples=lab.load_gz(HERE/f"examples/{k}.json.gz")
        bank=lab.load_gz(HERE/f"bank/{k}.json.gz")
        rows=examples["cases"]+examples["adj"]+[v for r in bank for v in [r["main"],*r.get("neighbors",[])]]
        ids={tuple(r["p"]) for r in rows}
        assert len(ids)==len(rows)
        assert not any(tuple(map(int,m.make(seed,mode).case_id)) in ids
                       for seed in range(4000) for mode in ("standard","stress"))
        print(k,"minimum",dict(counts),"states",queries,"distinct scenes",len(ids),
              "no overlap with generator seeds 0..3999 in either variant")
    finally:
        worker.close()


if __name__=="__main__":
    for k in lab.KEYS:
        audit(k)
