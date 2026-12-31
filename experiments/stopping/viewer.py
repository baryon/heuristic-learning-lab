"""Offline T11 calibration paths and the coverage at each budget."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT, ROLES, MODES, read, locked, check


def build():
    locked()
    data = {}
    for r in ROLES:
        data[r] = {}
        for m in MODES:
            rows = read(r,m)
            data[r][m] = [x["tape"]+"/"+x["slots"]+"/"+str(x["success"]) for x in rows]
    return (ROOT/"viewer.html").read_text(encoding="utf-8").replace(
        "/*DATA*/",json.dumps(data,separators=(",",":")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    path = ROOT.parents[1]/"docs/stopping.html"
    if args.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer differs")
    else:
        path.write_text(build(),encoding="utf-8")
