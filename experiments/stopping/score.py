"""Audit the observation tree independently and distinguish discovery from stopping."""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import REC, ROOT, ROLES, MODES, check, dump, digest, load, locked, plan
from world import F, L, PAIRS, START

N = len(PAIRS)


def read(role, mode):
    with (REC/f"{role}-{mode}.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    check([int(r["i"]) for r in rows] == list(range(N)), "population")
    fixed = None
    if mode == "fixed":
        fixed = (REC/f"{role}-fixed.txt").read_text().strip()
    if mode == "prior":
        fixed = "".join(q["tape"] for q in load(plan(role))["queries"])
    return audit(rows, PAIRS, fixed)


def audit(rows, population, fixed=None):
    # With a pure policy the observed positions alone determine the next action.
    # Reconstruct each device separately, using list insertion and indexed copies.
    actions, first_order, split = {}, {}, set()
    count = Counter()
    for r, code in zip(rows, population, strict=True):
        tape, slots = r["tape"], r["slots"]
        check(len(tape)==len(slots)<=16 and set(tape+slots)<=set(START),"history")
        if fixed is not None:
            check(fixed.startswith(tape),"fixed tape")
        order = list(START)
        for t,x in enumerate(tape):
            if t == 8:
                order = list(START)
            key = slots[:t]
            count[key] += 1
            check(actions.setdefault(key,x)==x, "decision uses unobserved state")
            state = "".join(order)
            if first_order.setdefault(key,state) != state:
                split.add(key)
            j = order.index(x)
            check(str(j)==slots[t],"false observation")
            if j<3:
                order.insert(0,order.pop(j))
            else:
                m = code[:5] if j==3 else code[5:]
                order = [order[int(v)] for v in m]
        decision = r["decision"]
        check(decision in ("-","!") or (len(decision)==10 and
              sorted(decision[:5])==sorted(decision[5:])==list(START)), "invalid declaration")
        count[slots] += 1
        check(actions.setdefault(slots,decision)==decision,"inconsistent terminal")

    results = []
    for r, code in zip(rows, population, strict=True):
        tape, slots, d = r["tape"], r["slots"], r["decision"]
        n = len(slots)
        path = [count[slots[:t]] for t in range(n+1)]
        first = next((i for i,v in enumerate(path) if v==1), None)
        declared = d not in ("-","!")
        ok = d==code and path[-1]==1
        if fixed is not None:
            check((ok and first==n) or (n==16 and first is None and d=="-"), "fixed stop")
        possible = sum(slots[:t] in split for t in range(n))
        reduced = sum(a>b for a,b in zip(path,path[1:]))
        check(reduced <= possible, "inconsistent split")
        results.append(dict(tape=tape, slots=slots, decision=d, path=path, first=first,
                            pulls=n, cost=n if ok else 17, success=int(ok),
                            unique_cost=first if first is not None else 17,
                            wasted=n-first if first is not None else 0,
                            early=int(declared and path[-1]>1), lucky=int(d==code and path[-1]>1),
                            wrong=int(declared and d!=code), absent=int(d=="-"), errors=int(d=="!"),
                            reduced=reduced, flat=n-reduced, missed_split=possible-reduced))
    return results


def metrics(rows):
    n = len(rows)
    out = {k:sum(r[k] for r in rows) for k in
           ("cost","success","pulls","unique_cost","wasted","early","lucky","wrong",
            "absent","errors","reduced","flat","missed_split")}
    out["mean"] = out["cost"]/n
    out["median"] = median(r["cost"] for r in rows)
    out["spent_all"] = sum(r["pulls"]==16 for r in rows)
    out["by10"] = sum(r["cost"]<=10 for r in rows)
    out["at_unique"] = sum(r["first"]==r["pulls"] and r["success"] for r in rows)
    out["forced_cost"] = 16*out["success"] + 17*(n-out["success"])
    out["histogram"] = [sum(r["cost"]==i for r in rows) for i in range(1,18)]
    out["depth"] = []
    for t in range(16):
        moves = {r["slots"][:t]:r["tape"][t] for r in rows if r["pulls"]>t}
        out["depth"].append(dict(branches=len(moves), tools=sorted(set(moves.values())),
                                active=sum(r["pulls"]>t for r in rows)))
    out["examples"] = {k:rows[PAIRS.index(rule)] for k,rule in [("F",F),("L",L)]}
    check(out["pulls"]==out["reduced"]+out["flat"], "pull accounting")
    check(out["success"]+out["wrong"]+out["lucky"]+out["absent"]+out["errors"]==n, "outcomes")
    return out


def paired(auto, baseline):
    diff = [a["cost"]-b["cost"] for a,b in zip(auto,baseline,strict=True)]
    return dict(mean=sum(diff)/len(diff), better=sum(d<0 for d in diff),
                same=diff.count(0), worse=sum(d>0 for d in diff))


def summarize():
    locked()
    report = {}
    for r in ROLES:
        data = {m:read(r,m) for m in MODES}
        report[r] = dict(results={m:metrics(rows) for m,rows in data.items()},
                         differences={m:paired(data["auto"],data[m]) for m in MODES[1:]})
    return report


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    archive, summary = ROOT/"archive.json", ROOT/"summary.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    data = summarize()
    if args.seal:
        dump(summary,data)
        dump(archive,manifest())
    check(load(summary)==data, "summary mismatch")
    for role,row in data.items():
        print(role,row["differences"])
        for mode,m in row["results"].items():
            print(mode,m["success"],m["mean"],"errors",m["errors"])
