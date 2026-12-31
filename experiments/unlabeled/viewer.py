"""Generate the offline T15 comparison page from archived choices."""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import ROOT, ROLES, check, load, seeds
from run import path
from world import HIDDEN, KNOWN, KINDS, sample, observe


def content():
    data = dict(stats=load(ROOT/"summary.json"),hidden=HIDDEN,known=KNOWN,sample=[])
    for seed in seeds()[:8]:
        t,_,orders = sample(seed)
        item = dict(tape=t,orders=orders)
        for k in KINDS:
            item[k] = dict(slots=observe(t,k),truth="".join(observe(o,k) for o in orders))
        data["sample"].append(item)
    for r in ROLES:
        with gzip.open(path(r),"rt") as f:
            for row in csv.DictReader(f):
                i = int(row["i"])
                if i>=8:
                    break
                d = data["sample"][i][row["kind"]].setdefault(r,{})
                d[row["mode"]] = dict(t=row["test"],a=row["answers"],novel=int(row["novel"]),
                                      y=row["predictions"] or "?"*768)
    return (ROOT/"viewer.html").read_text().replace("__DATA__",json.dumps(data,separators=(",",":")))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"unlabeled.html"
    if parser.parse_args().check:
        check(content()==dest.read_text(),"viewer")
    else:
        dest.write_text(content())
