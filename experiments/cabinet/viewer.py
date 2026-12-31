"""Compact standalone cabinet viewer. Each branch gets its own physical history."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import ROOT, TAGS, KINDS, world, check, read_tag, samples


def build():
    seeds = samples()
    data = {}
    for kind in KINDS:
        rows = []
        for seed in seeds:
            orders, visible, _, rules = zip(*world.flow(seed,kind))
            rows.append(["".join(orders), "".join(str(int(b)) for b in visible),
                         "".join(rules), world.limits(seed), {}])
        data[kind] = rows
    for tag in TAGS:
        for m,kinds in read_tag(tag,seeds).items():
            for k,runs in kinds.items():
                for i,r in enumerate(runs):
                    a = r["row"]
                    probes = {j:v for j,v in enumerate(a["actual"]) if v!="-"}
                    data[k][i][4][tag+"-"+m] = [a["guesses"],probes,a["alarms"].find("1"),r["score"]]
    return (ROOT/"viewer.html").read_text(encoding="utf-8").replace(
        "/*DATA*/", json.dumps(data,separators=(",",":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    path = ROOT.parents[1]/"docs/cabinet.html"
    if args.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer differs")
    else:
        path.write_text(build(),encoding="utf-8")
