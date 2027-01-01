"""Pack the complete check calendar with the observed window for each stream."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import bounds
from repair import ROOT,ROLES,ARMS,WINDOW,records,check,seeds,cases,targeted


def dataset():
    data = []
    for seed,row in zip(seeds(),records(),strict=True):
        _,scenarios = cases(seed)
        first,end,x = scenarios["clear"][0]
        item = dict(first=first,end=end,old=x)
        for r in ROLES:
            dates = list(map(int,row[f"{r}-clear-plan"]["checks"]))
            v = {"dates":dates}
            for name,events in scenarios.items():
                start,target = bounds(events)
                out = []
                for a in ARMS:
                    d = row[f"{r}-{name}-{a}"]
                    checks = d["checks"]
                    check(list(map(int,checks))==dates,"dates")
                    check(all(q==targeted(q[0]) for q,_ in checks.values()),"targets")
                    out.append(["".join(q[0] for q,_ in checks.values()),
                                d["states"][start-1:start-1+WINDOW]])
                v[name] = dict(start=start,target=target,arms=out)
            item[r] = v
        data.append(item)
    return data


def render():
    raw = json.dumps(dataset(),separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"makeup.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
