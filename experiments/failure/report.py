"""Recompute T3 data integrity and paired results using only the standard library."""
import argparse
import csv
import hashlib
import math
import random
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import (HERE, REC, OUT, PAIRS, PROBS, SIZES, dump, inputs, load,
                   read_rows, require, snapshots, versions)
from lab import archive_hashes


def rates(rows):
    wins = sum(r["score"] for r in rows)
    return {"wins": wins, "n": len(rows), "rate": round(wins/len(rows), 6),
            "outcomes": dict(Counter(r["status"] for r in rows))}


def diff(old, new):
    require([r["case"] for r in old] == [r["case"] for r in new], "unpaired")
    counts = Counter((x["score"], y["score"]) for x,y in zip(old,new))
    out = {"gains": counts[0,1], "losses": counts[1,0], "both_won": counts[1,1],
           "both_failed": counts[0,0], "net": counts[0,1]-counts[1,0]}
    if "moves" in old[0]:
        out["identical_paths"] = sum(x["moves"] == y["moves"] for x,y in zip(old,new))
    return out


def interval(deltas):
    rng = random.Random(20261231)
    n = len(deltas)
    draws = sorted(sum(rng.choices(deltas, k=n))/n for _ in range(10000))
    return [round(draws[i], 6) for i in (249,9749)]


def compare(table):
    result = {"pairs": {}}
    arms = {x: [] for x in "ABC"}
    diffs = []
    signs = []
    for i in PAIRS:
        a, b, c = (table[f"A{i}"], table[f"B{i}_2"], table[f"C{i}_2"])
        for x,rows in zip("ABC", (a,b,c)):
            arms[x].extend(rows)
        data = {"A": rates(a), "B": rates(b), "C": rates(c),
                "AB": diff(a,b), "AC": diff(a,c), "BC": diff(b,c)}
        result["pairs"][str(i)] = data
        diffs.append([y["score"]-x["score"] for x,y in zip(b,c)])
        signs.append(data["BC"]["net"])
    result["arms"] = {key:rates(rows) for key,rows in arms.items()}
    for x,y in ("AB","AC","BC"):
        result[x+y] = diff(arms[x],arms[y])
    pos = sum(x > 0 for x in signs)
    neg = sum(x < 0 for x in signs)
    n = pos + neg
    p = min(1., 2*sum(math.comb(n, j) for j in range(min(pos,neg)+1))/2**n)
    per_map = [mean(delta) for delta in zip(*diffs, strict=True)]
    result["C_minus_B"] = {"rate": round(mean(per_map),6), "map_bootstrap95": interval(per_map),
                           "positive": pos, "negative": neg, "ties": len(signs)-n, "sign_test_p": p}
    return result


def analyze_gaps(group, items, table):
    with (HERE / f"gaps-{group}.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    require([r["case"] for r in rows] == [c for _,c in items], "misaligned gaps")
    for r in rows:
        require(hashlib.sha256(r["map"].encode()).hexdigest() == r["case"], "map mismatch")
    summary = {"known_p_optimal": round(mean(float(r["optimal"]) for r in rows), 7)}
    for arm in "ABC":
        gaps = [float(r[name]) for name in table if name.startswith(arm) for r in rows if r[name]]
        summary[arm] = {"mean_gap": round(mean(gaps), 7) if gaps else None, "count": len(gaps)}
    return summary


def count_feedback(text):
    counts = Counter()
    for line in text.splitlines():
        if line.startswith("训练索引"):
            counts[line.split("，")[1]] += 1
        if not line.startswith("0 "):
            continue
        pos = 0
        for item in line.split()[1:]:
            a, dest = "LDRU".index(item[0]), int(item[1:])
            neighbors = [pos-1 if pos%8 else pos, pos+8 if pos<56 else pos,
                         pos+1 if pos%8 < 7 else pos, pos-8 if pos>=8 else pos]
            straight = dest == neighbors[a]
            slip = dest in (neighbors[a-1], neighbors[(a+1)%4])
            require(straight or slip, "invalid feedback move")
            counts["ambiguous" if straight and slip else "straight" if straight else "slip"] += 1
            pos = dest
    return counts


def summarize():
    plan, lock = load(REC / "plan.json"), load(REC / "freeze.json")
    require(plan["inputs"] == inputs(), "changed experiment")
    require(lock["versions"] == snapshots(), "source change")
    require(set(snapshots()) == {v for i in PAIRS for v in versions(i)}, "incomplete versions")
    seen, layouts = set(), set()
    samples = {}
    for name,n in SIZES.items():
        cases = load(REC / f"{name}.json")
        items = samples[name] = cases["items"]
        require(len(items)==n, "wrong sample size")
        if name in ("test","stress"):
            require(cases["time"] >= lock["time"], "premature draw")
        for seed, case in items:
            for value in (seed >> 63, seed % 2**63):
                require(value not in seen, "repeated random stream")
                seen.add(value)
            require(case not in layouts, "repeated layout")
            layouts.add(case)
    totals = Counter()

    def read(group, names, p, prefix=None):
        tables = {}
        for v in names:
            f = OUT / f"{prefix or group}.{v}.csv"
            meta = load(f.with_suffix(".json"))
            require(meta["policy"] == lock["versions"][v] and meta["p"] == p, "evaluation changed")
            rows = tables[v] = read_rows(f)
            require([[r["seed"],r["case"]] for r in rows] == samples[group], "sample changed")
            for r in rows:
                require(r["score"] == int(r["status"]=="won") and 0 <= r["steps"] <= 200, "bad outcome")
                if "moves" in r and r["status"] in ("won","expired","hole"):
                    require(len(r["moves"])==3*r["steps"], "truncated moves")
                totals["actions"] += r["steps"]
                totals["episodes"] += 1
                totals[r["status"]] += 1
        return tables

    cal = load(REC / "calibration.json")
    counts = []
    for idx,rate in enumerate(PROBS):
        data = read("cal",[f"A{i}" for i in PAIRS],rate,f"cal{idx}")
        counts.append(sum(x["score"] for rows in data.values() for x in rows))
        if 108 <= counts[-1] <= 252:
            break
    p = PROBS[min(range(len(counts)), key=lambda j: abs(counts[j]-180))]
    require(cal == {"wins": counts, "n": 360, "p": p}, "unexpected calibration")
    summary = {"maps": len(layouts), "calibration": cal, "train": {}}
    examples = Counter()
    for i in PAIRS:
        rows = read(f"train{i}", versions(i), p)
        summary["train"][str(i)] = {v:rates(x) for v,x in rows.items()}
        for v in (f"A{i}", f"C{i}_1"):
            notes = (REC / f"examples-{v}.txt").read_text(encoding="utf-8")
            examples.update(count_feedback(notes))
            expected = [f"训练索引 {j}，{r['status']}" for j,r in enumerate(rows[v])
                        if r["status"] in ("hole", "expired")][:8]
            require([x for x in notes.splitlines() if x.startswith("训练索引")] == expected, "feedback changed")
    for group in ("test","stress"):
        table = read(group,[v for v in snapshots() if not v.endswith("_1")],p)
        summary[group] = compare(table)
        summary[group]["diagnostic"] = analyze_gaps(group,samples[group],table)
    summary["totals"] = dict(totals)
    summary["feedback"] = dict(examples)
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal", action="store_true")
    args = cli.parse_args()
    path, archive = HERE / "summary.json", HERE / "archive.json"
    if not args.seal:
        require(load(archive)==archive_hashes(HERE), "archive differs")
    report = summarize()
    if args.seal:
        require(not archive.exists(), "already sealed")
        dump(path, report)
        dump(archive, archive_hashes(HERE))
    require(load(path)==report, "summary mismatch")
    print(report["maps"], "maps", report["totals"])
    for group in ("test","stress"):
        r = report[group]
        print(group, {k:v["wins"] for k,v in r["arms"].items()},r["C_minus_B"])
