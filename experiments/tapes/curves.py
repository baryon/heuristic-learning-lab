"""Post-hoc budget comparison. Reuse only the stored paired samples."""
import argparse
import csv
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import N, ROOT, check, encode, load, measure, write


def curves():
    with (ROOT/"controls.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    report = load(ROOT/"summary.json")
    check(len(rows)==2*N,"sample size")
    out = {}
    for n in range(2,9):
        per = {k:[] for k in ("uniform", "prefix")}
        for i in range(N):
            a,b = rows[2*i:2*i+2]
            for t in ("tape1","tape2"):
                check(a[t][2:] == b[t][2:], "unpaired tail")
            for r,k in zip((a,b),per,strict=True):
                check(r["kind"]==k and int(r["i"])==i, "order")
                m = measure((r["tape1"][:n], r["tape2"][:n]))
                if n==8:
                    check(all(int(r[field])==v for field,v in m.items()),"full length")
                per[k].append(m)
        groups = {}
        for k, members in per.items():
            groups[k] = dict(
                distinguish=sum(bool(m["first"]) for m in members),
                F=sum(m["F"]==1 for m in members),
                L=sum(m["L"]==1 for m in members),
                both=sum(m["F"]==m["L"]==1 for m in members))
        for truth in "FL":
            groups[truth] = dict(
                rescued=sum(a[truth]>1 and b[truth]==1 for a,b in zip(*per.values(),strict=True)),
                lost=sum(a[truth]==1 and b[truth]>1 for a,b in zip(*per.values(),strict=True)))
            check(groups[truth]["rescued"]-groups[truth]["lost"] ==
                  groups["prefix"][truth]-groups["uniform"][truth], "net")
            if n == 8:
                for k in per:
                    check(report["controls"][k][truth]["unique"] == groups[k][truth], "link")
        out[str(2*n)] = groups
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal", action="store_true")
    args = cli.parse_args()
    result = curves()
    path = ROOT / "budgets.json"
    if args.seal:
        write(path,encode(result))
    check(load(path) == result,"budget curves")
    for n,m in result.items():
        print(n,m)
