"""Self-contained day-by-day stream explorer."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT,load,check,report,seeds,streams,KINDS


def render():
    stats,traces = report()
    if (ROOT/"summary.json").exists():
        check(stats==load(ROOT/"summary.json"),"summary")
    # Include each job once per seed, never as an input to another stream.
    data = dict(traces=traces,jobs=[streams(seed)[0] for seed in seeds()],kinds=KINDS)
    raw = json.dumps(data,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"patrol.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
