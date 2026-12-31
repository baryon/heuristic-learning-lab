"""Recompute the paired comparison from saved files without a simulator."""
import argparse
import math
import random
import sys
from array import array
from collections import Counter
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import (HERE, RECORD, RESULTS, SIZES, cases,
                        contract, dump, load, read_rows, require, snapshots)
from lab import archive_hashes


def stats(rows):
    costs = [501 - r["score"] for r in rows]
    return {"n": len(rows), "won": sum(x < 501 for x in costs), "within100": sum(x <= 100 for x in costs),
            "cost": round(mean(costs), 4), "median": median(costs),
            "outcomes": dict(Counter(r["status"] for r in rows))}


def bootstrap(delta, indices):
    draws = sorted(sum(delta[i] for i in sample) / len(delta) for sample in indices)
    return [round(draws[i], 4) for i in (249, 9749)]


def comparison(old, new, indices):
    delta = [b["score"] - a["score"] for a, b in zip(old, new, strict=True)]
    draws = bootstrap(delta, indices)
    return {"saved": round(mean(delta), 4),
            "bootstrap95": draws,
            "faster": sum(d > 0 for d in delta), "same": delta.count(0),
            "slower": sum(d < 0 for d in delta)}


def summarize():
    require(load(RECORD / "plan.json")["contract"] == contract(), "changed protocol")
    lock = load(RECORD / "freeze.json")
    require(lock["versions"] == snapshots(), "changed policies")
    pairs = lock["pairs"]
    require(bool(pairs) and len(set(pairs)) == len(pairs), "ambiguous developer pairs")
    require(set(lock["versions"]) == {"A"} | {
        f"{arm}{i}_{r}" for i in pairs for arm in "BC" for r in (1, 2)}, "incomplete pair")
    for group in ("test", "stress"):
        require(load(RECORD / (group + ".json"))["created"] >= lock["created"],
                "held-out draw predates policy freeze")
    seeds, states = set(), set()
    data = {"pairs": pairs, "trials": 0, "actions": 0, "groups": {}}
    for group, n in SIZES.items():
        sample = cases(group)
        for seed, case in sample:
            require(seed not in seeds and case not in states, "repeated start")
            seeds.add(seed)
            states.add(case)
        rows = {}
        for name, digest in lock["versions"].items():
            if group != "train" and name.endswith("_1"):
                continue
            path = RESULTS / f"{group}.{name}.csv"
            require(load(path.with_suffix(".json"))["policy"] == digest, "policy mismatch")
            table = rows[name] = read_rows(path)
            require([[r["seed"], r["case"]] for r in table] == sample, "pairing mismatch")
            for r in table:
                expected = 501 - r["steps"] if r["status"] == "won" else 0
                require(0 <= r["steps"] <= 500 and r["score"] == expected, "score mismatch")
            data["trials"] += n
            data["actions"] += sum(r["steps"] for r in table)
        item = data["groups"][group] = {"versions": {k: stats(v) for k,v in rows.items()}}
        if group == "train":
            continue
        rng = random.Random(20261231)
        # Resample starts once for all frozen versions, preserving the pairing.
        indices = [array("H", rng.choices(range(n), k=n)) for _ in range(10000)]
        item["comparisons"] = {}
        for i in pairs:
            a, b, c = rows["A"], rows[f"B{i}_2"], rows[f"C{i}_2"]
            item["comparisons"][i] = {key: comparison(old, new, indices)
                                       for key, old, new in (("A-B",a,b),("A-C",a,c),("B-C",b,c))}
        item["arms"] = {"A": stats(rows["A"])}
        for arm in "BC":
            item["arms"][arm] = stats([r for i in pairs for r in rows[f"{arm}{i}_2"]])
        deltas = [item["comparisons"][i]["B-C"]["saved"] for i in pairs]
        plus, minus = sum(d > 0 for d in deltas), sum(d < 0 for d in deltas)
        m = plus + minus
        p = min(1.0, 2 * sum(math.comb(m, k) for k in range(min(plus, minus)+1)) / 2**m)
        per_start = [mean(rows[f"C{i}_2"][s]["score"] - rows[f"B{i}_2"][s]["score"]
                          for i in pairs) for s in range(n)]
        item["C_over_B"] = {"mean_saved": round(mean(per_start), 4),
                            "fixed_programs_bootstrap95": bootstrap(per_start, indices),
                            "positive": plus,
                            "negative": minus, "sign_test_p": p}
    data["starts"] = len(states)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true", help="seal new results once")
    args = parser.parse_args()
    summary = HERE / "summary.json"
    archive = HERE / "archive.json"
    if not args.seal:
        require(load(archive) == archive_hashes(HERE), "archive has changed")
    report = summarize()
    if args.seal:
        require(not archive.exists(), "archive exists")
        dump(summary, report)
        dump(archive, archive_hashes(HERE))
    require(load(summary) == report, "summary differs")
    print(report["starts"], "starts,", report["trials"], "episodes,", report["actions"], "actions")
    for key in ("test", "stress"):
        part = report["groups"][key]
        print(key, {k: v["cost"] for k, v in part["arms"].items()}, part["C_over_B"])


if __name__ == "__main__":
    main()
