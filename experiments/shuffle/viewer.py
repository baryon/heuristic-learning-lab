"""Render T16 score comparisons and individual allocation records."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import decode
from trial import ROOT, ROLES, KNOWN, HIDDEN, KINDS, observe, fixed, load, check


def render():
    info = dict(stats=load(ROOT/"summary.json"),known=KNOWN,hidden=HIDDEN,
                fixed={k:observe(fixed("B"),k) for k in KINDS},
                blocks={r:decode(r) for r in ROLES})
    return (ROOT/"viewer.html").read_text().replace("__DATA__",json.dumps(info,separators=(",",":")))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    target = ROOT.parents[1]/"docs"/"shuffle.html"
    if p.parse_args().check:
        check(render()==target.read_text(),"viewer")
    else:
        target.write_text(render())
