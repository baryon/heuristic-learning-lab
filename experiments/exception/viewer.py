"""Build the offline T21 diagnosis simulator from the verified records."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import HERE,report,check,load
from mechanism import SETTINGS,TOOLS,probe,read


def render():
    stats = report()
    if (HERE/"summary.json").exists():
        expected = load(HERE/"summary.json")
        expected.pop("census")
        check(stats==expected,"summary")
    alternatives = {x:dict(t=probe(x),reads={s:read(probe(x),s) for s in SETTINGS}) for x in TOOLS}
    totals = {k:v["total"] for k,v in stats["results"].items()}
    data = json.dumps(dict(opts=SETTINGS,rows=stats["original"],totals=totals,
                           variants=alternatives),separators=(",",":")).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = HERE.parents[1]/"docs"/"exception.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
