"""Post hoc only. Compare all trial scene pairs differing by exactly one removed stripe."""
import sys
from pathlib import Path
from itertools import combinations

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from metrics import signals, difference
from audit import read, evidence
from pairs import encode


def run():
    d=ROOT/"public/V"
    items={}
    for r in read(d/"ledger.json")["attempts"].values():
        if r["state"]=="done":
            for side,record in r["sides"].items():
                items[record["tag"]]=r["body"][side]
    comparisons=[]
    for a,b in combinations(sorted(items),2):
        x=items[a].copy()
        y=items[b].copy()
        p=set(map(tuple,x.pop("paint")))
        q=set(map(tuple,y.pop("paint")))
        if x!=y or len(p^q)!=1:
            continue
        if p<q:
            a,b=b,a
        rows=[read(d/(k+".json")) for k in (a,b)]
        streams=[list(signals(evidence(d,r))) for r in rows]
        delta=difference(*streams)
        n=delta["first"]["wheels"]
        points=[]
        if n is not None:
            for tape in streams:
                points.append([dict(index=i,chosen=tape[i][3],wheels=tape[i][5],bright=tape[i][2])
                               for i in range(max(n-1,0),min(n+3,len(tape)))])
        comparisons.append(dict(with_line=a,without_line=b,line=list(p^q)[0],
                            outcome=[r["score"]["status"] for r in rows],delta=delta,window=points))
    return comparisons


if __name__=="__main__":
    print(encode(run()))
