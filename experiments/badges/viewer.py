"""Produce matched, event-aligned totals without exposing future labels to policies."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (ROOT,ROLES,ARMS,KINDS,WIDTH,HIGH,records,seeds,machines,
                   drift,windows,summary,check)

STEP = 12
OFFSETS = range(-WIDTH,240,STEP)


def pack(seed,row):
    a,hot,paths = machines(seed)
    d = dict(a=a,hot=hot)
    for r in ROLES:
        for k,path in paths.items():
            for arm in ARMS:
                key = f"{r}-{k}-{arm}"
                t = drift.trace(row[key],path,arm)
                spans = []
                for lo,hi in windows(a).values():
                    m = summary(t,path,lo,hi)
                    spans.append([m["hit"],m["both"],m["high_n"],m["high_correct"],m["low_correct"]])
                bins = []
                for offset in OFFSETS:
                    lo = a-1+offset
                    at = range(lo,lo+STEP)
                    high = [j for j in at if path[j][3]==HIGH]
                    yes = sum(t["advice"][j]=="1" for j in high)
                    bins.append([len(high),yes,t["advice"].count("1",lo,lo+STEP)-yes])
                d[key] = [spans,bins]
    return d


def render():
    data = [pack(s,row) for s,row in zip(seeds(),records(),strict=True)]
    raw = json.dumps(data,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"badges.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
