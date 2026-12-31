"""After-the-fact breakdown of sparse-feedback streams with a returning fault."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROLES, read_group, locked, check


def phases(role):
    totals = {name:Counter() for name in ("before","fault","after")}
    data=read_group(role,"return",False,locked())
    for a,b in zip(data["auto"],data["none"],strict=True):
        for t,(u,v) in enumerate(zip(a["won"],b["won"],strict=True),1):
            r=totals["before" if t<a["first"] else "fault" if t<a["stop"] else "after"]
            r["steps"]+=1
            r["queries"]+=int(t in a["q"])
            r["auto"]+=u
            r["none"]+=v
            r["net"]+=u-v
    check(sum(r["net"] for r in totals.values())==
          sum(r["score"] for r in data["auto"])-sum(r["score"] for r in data["none"]),"net")
    return totals


if __name__=="__main__":
    for role in ROLES:
        for phase,values in phases(role).items():
            print(role,phase,dict(values))
