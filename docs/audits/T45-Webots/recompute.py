"""Recompute descriptive summaries from the public records, not a new blind test."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
FIELD = ROOT / "experiments/fieldtests"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def discovery():
    dev = read(FIELD / "developments.csv")
    attempts = read(FIELD / "attempts.csv")
    decisions = read(FIELD / "decisions.csv")
    require(len(attempts) == 1246 and len(dev) == 18, "unexpected development count")
    arms = {}
    for arm in "012":
        group = sorted((d for d in dev if d["arm"] == arm),
                       key=lambda d: (d["task"], d["rep"]))
        require([d["task"]+d["rep"] for d in group] == "C1 C2 C3 L1 L2 L3".split(),
                "incomplete assignment")
        counts, core_counts = [], []
        for d in group:
            rows = [r for r in attempts if r["name"] == d["name"]]
            hits = [r for r in rows if int(r["contrast"])]
            require((len(rows), len(hits)) == (int(d["attempts"]), int(d["contrasts"])),
                    "inconsistent ledger")
            counts.append(len(hits))
            core_counts.append(sum("core-" in r["scope_win_hits"] for r in hits))
        total = sum(int(d["attempts"]) for d in group)
        arms["A"+arm] = dict(attempts=total, invalid=sum(int(d["invalid"]) for d in group),
                              raw_pairs=counts, raw_total=sum(counts),
                              raw_share_pct=round(100*sum(counts)/total, 2),
                              core_pairs=core_counts,
                              core_new=[int(d["core"]) if d["core"] else None for d in group])
    return dict(order="C1 C2 C3 L1 L2 L3", arms=arms,
                claims=Counter(d["status"]+"/"+d["source"] for d in decisions))


def timing():
    paired = read(FIELD / "timing/paired.csv")
    require(len(paired) == 2400, "unexpected row count")
    output = {}
    for mode in ("X", "K", "B", "N", "E1", "E2"):
        rows = [r for r in paired if r["mode"] == mode]
        require(len(rows) == len({r["number"] for r in rows}) == 400, "device count")
        delta = sum(int(r["P"])-int(r["T"]) for r in rows) / len(rows)
        wins = [sum(int(r[p+"_hits28"]) >= 6 for r in rows) for p in ("T", "P")]
        output[mode] = dict(P_minus_T=delta, wins_T_P=wins)
    x, k = (output[m]["P_minus_T"] for m in ("X", "K"))
    return dict(by_mode=output, two_mode_break_even_X_pct=round(-100*k/(x-k), 2))


def tracks():
    path = ROOT / "experiments/track-design/results.json"
    routes = json.loads(path.read_text(encoding="utf-8"))["public"]
    runs = [r[k] for r in routes.values() for k in ("candidate", "witness")]
    return dict(routes=Counter(r["scope"] for r in routes.values()),
                outcomes=Counter(i for a in runs for i in a["outcomes"]),
                sum_of_within_condition_RGB_counts=sum(a["distinct_rgb"] for a in runs))


def pens(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == "2f5bd7b93d0ff0c172771f6a3da197122d138a62dabb8c3a52af4aa2cd3acb74",
            "expected unitree/1000b.csv from 2bab99e")
    records = read(path)
    require(len(records) == 2560, "unexpected upstream row count")
    output = {}
    for diameter in ("14.4", "19.2"):
        rows = [r for r in records if r["pen_mm"] == diameter]
        require(len(rows) == len({r["seed"] for r in rows}) == 512, "unpaired drops")
        pairs = [(int(r["365b_pass"]), int(r["1000b_pass"])) for r in rows]
        output[diameter] = dict(before=sum(a for a, b in pairs), after=sum(b for a, b in pairs),
                                gained=pairs.count((0, 1)), lost=pairs.count((1, 0)))
    return output


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pens", type=Path, help="optional upstream unitree/1000b.csv")
    args = cli.parse_args()
    report = dict(discovery=discovery(), timing=timing(), tracks=tracks())
    if args.pens:
        report["pen_simulation"] = pens(args.pens)
    print(json.dumps(report, ensure_ascii=False, indent=2))
