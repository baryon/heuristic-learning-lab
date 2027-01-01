"""Post-hoc cross-checks of the published T39 interpretation. No policy execution."""
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def audit():
    record("summary")
    record("evidence")
    piece = [tuple(max(0,h-k*abs(x-y+d)) for x in range(7) for y in range(7))
             for d,h,k in product(range(-3,4),range(3,7),range(1,4))]
    # Reflect one band in the vertical axis to obtain the second diagonal.
    raw = {tuple(min(9,f[j]+g[j//7*7+6-j%7]) for j in range(49)) for f in piece for g in piece}
    rejected = raw-set(J.population())
    require(len(raw)==7056 and len(rejected)==523,"reconstructed wider family")
    reports = load(ROOT/"summary.json")["reps"]
    evidence = load(ROOT/"evidence.json")
    equal = errors = total = steps = 0
    misses = []
    for i in REPS:
        best = reports[i]["best"]
        for g in ("train","valid","blind"):
            for p in (folder(i)/"results"/g).glob("*.json"):
                for r in rows(i,g,p.stem):
                    total += 1
                    steps += r["steps"]
                    if not r["ok"]:
                        require(p.stem=="A0" and r["decisions"]==[[None,"NameError"]],"failure type")
                        errors += 1
        for r,t in zip(rows(i,"blind",best["A"]+"C"),rows(i,"blind",best["C"]),strict=True):
            require(r["visible"]==t["visible"],"records")
            equal += r["decisions"][-1][0][1]==t["decisions"][-1][0][1]
        for m in MODES:
            for a,v in best.items():
                for n in evidence[i][m][a]["only_candidate_missed"]:
                    table = tuple(rows(i,"blind",v)[n-1]["decisions"][-1][0][1])
                    fixed = [x for x in range(7) if len(set(table[7*x:7*x+7]))==1]
                    require(table in rejected and fixed,"undiscovered factory filter")
                    misses.append((i,m,a,n,fixed))
    print("Matching terminal tables on same random stream",equal)
    print("Misses after unique evidence and constant rows",misses)
    require(equal==1200 and len(misses)==4,"reading of evidence")
    require((total,errors,steps)==(11400,1600,78400),"denominators")
    for m in MODES:
        for a in ARMS:
            unique = [sum(d["modes"][m]["info"][d["best"][a]]["unique_at"][t]
                          for d in reports.values()) for t in range(8)]
            print(m,a,"unique after each measurement",unique)


if __name__=="__main__":
    audit()
