"""All T20 transcripts projected into one offline page."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from world import read
from seal import ROOT,check,load


def render():
    stats,logs = report()
    if (ROOT/"summary.json").exists():
        check(stats==load(ROOT/"summary.json"),"summary")
    ids = {}
    pool = {}
    for k,log in logs.items():
        last = log[-1]
        if last["challenge"] is not None:
            r,t = last["challenge"]
            last["counter"] = [read(t,last["primary"]),read(t,r)]
        token = json.dumps(log,separators=(",",":"))
        ids[k] = pool.setdefault(token,len(pool))
    totals = {}
    for k,v in stats["results"].items():
        group = v["main"]
        totals[k] = [group["identified"],group["n"],group["cost"]]
    data = json.dumps(dict(pool=[json.loads(s) for s in pool],ids=ids,totals=totals),
                      separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"horizon.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
