"""Bundle a small exact browser simulator with T10's paired controls."""
import argparse
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import ROOT, check, load, measure


def build():
    summary = load(ROOT/"summary.json")
    with (ROOT/"controls.csv").open(newline="") as f:
        selected = next(row for row in csv.DictReader(f)
                        if row["kind"]=="uniform" and row["i"]=="2175")
    example = [selected[k][:4] for k in ("tape1","tape2")]
    m = measure(example)
    check(m["F"]==m["L"]==1,"sample 2175 no longer identifies both truths")
    data = dict(designs=summary["designs"], budgets=load(ROOT/"budgets.json"),
                example=example, n=summary["controls"]["uniform"]["n"])
    return (ROOT/"viewer.html").read_text(encoding="utf-8").replace(
        "/*DATA*/",json.dumps(data,separators=(",",":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    path = ROOT.parents[1]/"docs/tapes.html"
    if args.check:
        check(path.read_text(encoding="utf-8")==build(),"viewer differs")
    else:
        path.write_text(build(),encoding="utf-8")
