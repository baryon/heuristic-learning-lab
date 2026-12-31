"""Build all 552 trial replays and the development probe comparison."""
from pathlib import Path
import argparse
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report,ROOT,check,load,GROUPS
from comparison import compare


def render():
    summary,cases = report()
    if (ROOT/"summary.json").exists():
        check(summary==load(ROOT/"summary.json"),"summary")
    control = compare()
    check(control==load(ROOT/"fixed_summary.json"),"fixed summary")
    data = dict(**summary,groups=GROUPS,cases=cases,control=control)
    text = json.dumps(data,separators=(",",":"),ensure_ascii=False).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",text)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"rediscovery.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
