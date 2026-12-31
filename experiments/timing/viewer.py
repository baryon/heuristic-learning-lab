"""Build an offline T5 trace explorer from the sealed runs."""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import ROOT, ROLES, check, load, locked, path, tasks, world


def build():
    seeds = locked()
    data = {}
    for tag,kind,dense in tasks():
        with path(tag,kind,dense).open(newline="") as f:
            records = list(csv.DictReader(f))
        d = data.setdefault(tag+str(int(dense)),{})
        d[kind] = [[r["moves"],r["probes"],r["alarms"]] for r in records]
    sources=[]
    for seed in seeds:
        first,end,_ = world.source(seed)
        packed = "".join("".join(map(str,(*x[:3],y,int(seen))))
                         for x,y,seen,_ in world.inputs(seed,"stable",False))
        sources.append([first,end,packed])
    template = (ROOT/"viewer.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/",json.dumps([sources,data],separators=(",",":")))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--check",action="store_true")
    opts=cli.parse_args()
    dest=ROOT.parents[1]/"docs/query-timing.html"
    if opts.check:
        check(dest.read_text(encoding="utf-8")==build(),"viewer mismatch")
    else:
        dest.write_text(build(),encoding="utf-8")
