"""View both scores and the temporal contributions to each difference."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT, KINDS, TAGS, check, read_tag, samples


def build():
    seeds=samples()
    data={}
    for tag in TAGS:
        traces=read_tag(tag,seeds)
        data[tag]={kind:[[r["split"],"".join("Q" if m=="Q" else str(v)
                                       for m,v in zip(r["moves"],r["steps"],strict=True))]
                         for r in rows] for kind,rows in traces.items()}
    return (ROOT/"viewer.html").read_text(encoding="utf-8").replace(
        "/*DATA*/",json.dumps(data,separators=(",",":")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    opts=cli.parse_args()
    path=ROOT.parents[1]/"docs/relapse.html"
    if opts.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer changed")
    else:
        path.write_text(build(),encoding="utf-8")
