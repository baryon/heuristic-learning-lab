"""Replay the labels actually seen during discovery, then compare new outcomes."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT,R,ROLES,KINDS,WIDTH,target,read,records,seeds,machines,windows,check,load,drift


def evidence(role,name):
    source = load(R/role/(name+".json"))
    groups = source if name=="logs" else [source]
    items = []
    for series in groups:
        for j,row in enumerate(series[1:],1):
            q,y = row[-2:]
            items.append([series[j-1][1]+row[1],int(target(q)==row[0]),int(y!=read(q,""))])
    return items


def pack(seed,row):
    points,paths = machines(seed)
    out = {}
    for k,path in paths.items():
        for role in ROLES:
            for v in ("old","new","usual"):
                key = f"{role}-{k}-{v}"
                if key in row:
                    t = drift.trace(row[key],path,"usual" if v=="usual" else "auto")
                    out[key] = [t["hit"].count("1",i,j) for i,j in windows(points[k]).values()]
    return out


def render():
    steps = {r:{k:evidence(r,k) for k in ("logs","test")} for r in ROLES}
    data = [pack(s,row) for s,row in zip(seeds(2),records(),strict=True)]
    raw = json.dumps(dict(steps=steps,rows=data),separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"discover.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
