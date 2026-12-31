"""Build a standalone mixture calculator and paired replay."""
import argparse
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import ROOT, TAGS, SETTINGS, VARIANTS, group, seeds, check


def build():
    data={}
    for tag in TAGS:
        rows=[]
        for d in group(tag,"sparse",seeds()):
            cases=[]
            for kind in SETTINGS:
                c=d["cases"][kind]
                encoded=[]
                for v in VARIANTS:
                    r=c["versions"][v]
                    track="".join("Q" if a=="Q" else str(h) for a,h in zip(r["moves"],r["hits"],strict=True))
                    encoded.append([track,r["recheck"],r["changes"]])
                cases.append([c["confirmed"],encoded])
            rows.append([d["first"],d["split"],cases])
        data[tag]=rows
    page=(ROOT/"viewer.html").read_text(encoding="utf-8")
    return page.replace("/*TABLE*/", json.dumps(data,separators=(",",":")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args=cli.parse_args()
    target=ROOT.parents[1]/"docs/reversion.html"
    if args.check:
        check(target.read_text(encoding="utf-8")==build(),"viewer changed")
    else:
        target.write_text(build(),encoding="utf-8")
