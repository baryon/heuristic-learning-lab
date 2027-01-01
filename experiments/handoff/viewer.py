"""Interactive paired comparison with exact day-level inspection evidence."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shift import ROOT,ROLES,ARMS,GAPS,WINDOW,records,check,load,seeds,cases,truth


def render():
    rows = records()
    data = []
    for seed,row in zip(seeds(),rows,strict=True):
        _,scenarios = cases(seed)
        (_,d,x),(_,_,y) = scenarios[0]
        item = dict(end=d,old=x,new=y)
        for r in ROLES:
            # Only the decisions in the common 36-day window enter this view.
            item[r] = {}
            for g in GAPS:
                v = {}
                for a in ARMS:
                    src = row[f"{r}-{g}-{a}"]
                    s = d+g
                    checks = {i:q[0] for i,(q,z) in src["checks"].items() if s<=int(i)<s+WINDOW}
                    v[a] = [src["states"][s-1:s-1+WINDOW],checks]
                item[r][g] = v
        data.append(item)
    raw = json.dumps(dict(rows=data,gaps=GAPS),separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"handoff.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
