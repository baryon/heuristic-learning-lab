"""Offline view of hidden rates, actual tests and recommendations."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial_drift import (ROOT,ROLES,ARMS,N,LENGTH,KINDS,seeds,records,check,target,machines)


def pack(seed,row):
    a,b,paths = machines(seed)
    v = dict(a=a,b=b,old="".join(p[0] for p in paths["low"]))
    for name,path in paths.items():
        d = dict(fault="".join(p[2] or "-" for p in path))
        for r in ROLES:
            auto,usual = [row[f"{r}-{name}-{arm}"] for arm in ARMS]
            q = auto["proposal"]
            tested = "".join(target(q[i:i+12]) for i in range(0,len(q),12))
            d[r] = [s.ljust(LENGTH,"?") for s in (auto["usual"],tested,usual["usual"])]
        v[name] = d
    return v


def render():
    data = [pack(s,row) for s,row in zip(seeds(),records(),strict=True)]
    raw = json.dumps(data,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"drift.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
