"""Post-hoc selection check. No reassignment, new claims or changes to draws."""
from pathlib import Path
from fractions import Fraction
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import KEYS, actions, read, runtime
from oracle import model,solve
from confirm import pack, unpack
from probe import execute,stable

DIR=HERE/"preflight-followup"


def analyze(create,replay):
    if create:
        DIR.mkdir()
    report={}
    for k in KEYS:
        rows=[]
        for i,case in enumerate(read(HERE/f"checks/{k}.json")):
            b=case["baseline"]
            ref=case["reference"]
            if b["row"]["status"]!="lost" or ref["row"]["status"]!="won":
                continue
            p=case["params"]
            trace=actions(b)
            point=solve(k,p,trace)
            assert point["solvable"] and point["loss"] is not None
            tries=[(t,u) for t,a in enumerate(trace) for u in range(model(k,p)[2]) if u!=a]
            path=DIR/f"{k}-{i}.json.gz"
            if create:
                pack(path,[execute(k,p,b,t,u) for t,u in tries])
            stored=unpack(path)
            assert tries==[(r["t"],r["u"]) for r in stored]
            wins=[]
            for r in stored:
                t,u=r["t"],r["u"]
                if replay:
                    assert stable(execute(k,p,b,t,u)["run"])==stable(r["run"])
                if r["run"]["row"]["status"]=="won":
                    assert t<=point["loss"]
                    wins.append([t,u])
            rows.append(dict(index=i,loss=point["loss"],plan=point["path"],branches=len(tries),wins=wins))
        report[k]=rows
    return report


if __name__=="__main__":
    data=analyze("--run" in sys.argv,"--replay" in sys.argv)
    dest=DIR/"summary.json"
    if "--run" in sys.argv:
        runtime.dump(dest,data)
    assert read(dest)==data
    for k in KEYS+"*":
        rows=[r for n,rs in data.items() if n==k or k=="*" for r in rs]
        print(k,len(rows),sum(bool(r["wins"]) for r in rows),
              sum(any(t==r["loss"] for t,u in r["wins"]) for r in rows),
              sum(len(r["wins"]) for r in rows),sum(r["branches"] for r in rows),
              sum(Fraction(len(r["wins"]),r["branches"]) for r in rows))
