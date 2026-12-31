"""Embed the sealed T19 traces and aggregate scores in an offline page."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report
from run_trial import ROOT,check,load


def render():
    stats,traces = report()
    if (ROOT/"summary.json").exists():
        check(stats==load(ROOT/"summary.json"),"summary")
    data = json.dumps(dict(**stats,traces=traces),separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"saturation.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
