"""Fixed single-factor variants of T31 A. No fitting or trial outcomes."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/"method"
PREV = ROOT.parent/"forecast"
IDS = "13"
CODES = [i+f"{j:02d}" for i in IDS for j in range(1,21)]
PARENTS = [i+"A" for i in IDS]
# First five of each task are archived revisions. Remaining fifteen vary one assumption.
EDITS = {
    "1":[("1.22*soft",v+"*soft") for v in ("0.86","1.06","1.38","1.58")]
        +[(".56*soft",v+"*soft") for v in (".28",".42",".70",".84")]
        +[("5.95*",v+"*") for v in ("5.1","5.6","6.3","6.8")]
        +[("2.2*x+.96*y",v) for v in ("2.2*x+.55*y","2.2*x+1.35*y","1.9*x+1.2*y")],
    "3":[(".6*total/steps + .4*v",v) for v in
         ("v",".3*total/steps + .7*v",".9*total/steps + .1*v","total/steps")]
        +[(".0015",v) for v in (".0002",".0008",".003",".006",".012")]
        +[("p = k[i] * .2","p = "+v) for v in
          ("min(.95,k[i]*.22)","k[i]*.18",".1+k[i]/6",".3+k[i]*.1")]
        +[("payoff = v + 2*(hot==r)","payoff = v + "+v+"*(hot==r)") for v in ("1","3")],
}


def source(g):
    i,code = g[0],g[1:]
    if code=="A":
        return OLD/"records"/i/"v0.py"
    n = int(code)
    if n<=4:
        return OLD/"records"/(i+"G"+str((n-1)//2))/str(1+(n-1)%2)/"candidate.py"
    if n==5:
        return PREV/"records"/(i+"B")/"candidate.py"
    return ROOT/"variants"/(g+".py")


def render(g):
    old,new = EDITS[g[0]][int(g[1:])-6]
    original = source(g[0]+"A").read_text()
    assert old in original
    return original.replace(old,new).encode()
