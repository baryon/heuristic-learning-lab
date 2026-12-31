"""Reconstruct T8 scores from the frozen streams and audit the schedule."""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import (ROOT, KINDS, ROLES, MODES, SIZE, check, digest, dump,
                 load, path, samples, t7)
sys.path.insert(0, str(t7.ROOT))
from score import decode, common_prefix  # T7 scoring on unchanged task streams


def read(tag, seeds):
    data = {}
    mode = tag.split("-")[1]
    for kind in KINDS:
        with path(tag, kind).open(newline="") as f:
            rows = list(csv.DictReader(f))
        check([int(r["i"]) for r in rows] == list(range(SIZE)), "row order")
        lines = data[kind] = []
        for row, seed in zip(rows, seeds, strict=True):
            r = decode(row, seed, kind)
            if mode != "auto":
                check(sum(t < 64 for t in r["probes"]) <= 3, "early overspend")
            if mode in ("neutral", "check") and not r["failed"]:
                expected = "2011" if mode == "check" else "0000"
                check(r["probes"][64][:4] == expected, "forced test")
            r["score"] = sum(r["steps"])
            lines.append(r)
    for a, b in zip(*data.values(), strict=True):
        common_prefix(a, b, a["split"][2])
    return data


def audited(role, seeds):
    data = {m: read(f"{role}1-{m}", seeds) for m in MODES}
    data["original"] = read(role + "0-auto", seeds)
    for kind in KINDS:
        for auto, hold, blank, probe in zip(*(data[m][kind] for m in MODES), strict=True):
            early = [t for t in auto["probes"] if t < 64]
            if len(early) == 4:
                common_prefix(auto, hold, early[-1])
                check(early[-1] not in hold["probes"], "unreserved")
            else:
                common_prefix(auto, hold, 97)
            common_prefix(hold, blank, 64)
            common_prefix(hold, probe, 64)
        # A test at 64 cannot distinguish a recurrence in the future.
        for a, b in zip(data["check"]["recover"], data["check"]["relapse"], strict=True):
            if not (a["failed"] or b["failed"]):
                check(a["probes"][64] == "20113", "normal answer")
                expected = "20111" if b["split"][2] <= 64 else "20113"
                check(b["probes"][64] == expected, "relapse answer")
    return data


def compare(src, dst):
    diffs = []
    phases = [0, 0, 0]
    for a, b in zip(src, dst, strict=True):
        diffs.append(b["score"] - a["score"])
        early = sum(b["steps"][:63]) - sum(a["steps"][:63])
        same = b["steps"][63] - a["steps"][63]
        phases[0] += early
        phases[1] += same
        phases[2] += diffs[-1] - early - same
    check(sum(diffs) == sum(phases), "sum")
    return dict(n=len(diffs), net=sum(diffs), mean=sum(diffs)/len(diffs), phases=phases,
                wins=sum(d > 0 for d in diffs), ties=diffs.count(0),
                losses=sum(d < 0 for d in diffs)), diffs


def cluster(recovery, relapse):
    values = [(a+b)/2 for a,b in zip(recovery, relapse, strict=True)]
    n = len(values)
    rng = random.Random(8108)
    draws = sorted(sum(rng.choices(values, k=n))/n for _ in range(10000))
    return dict(mean=sum(values)/n, ci95=[draws[i] for i in (249, 9749)])


def crossing(recovery, relapse):
    if min(recovery, relapse) < 0 < max(recovery, relapse):
        return -recovery/(relapse-recovery)
    return None


def stats(lines):
    return dict(score=sum(r["score"] for r in lines),
                queries=sum(len(r["probes"]) for r in lines),
                at64=sum(64 in r["probes"] for r in lines),
                spent_four_before64=sum(sum(t < 64 for t in r["probes"]) == 4 for r in lines),
                errors=sum(r["failed"] for r in lines))


def summarize_role(data):
    report = {}
    diff = {}
    for k in KINDS:
        traces = {key:q[k] for key,q in data.items()}
        effects = {}
        for base, target in [("auto","hold"), ("hold","neutral"), ("neutral","check"),
                             ("auto","check"), ("original","auto"), ("original","check")]:
            item, ds = compare(traces[base], traces[target])
            effects[f"{target}-{base}"] = item
            if (base, target) == ("auto","check"):
                diff[k] = ds
        check(sum(effects[m]["net"] for m in ("hold-auto","neutral-hold","check-neutral"))
              == effects["check-auto"]["net"], "decomposition")
        report[k] = dict(scores={m:stats(lines) for m,lines in traces.items()}, effects=effects)
    main = cluster(*diff.values())
    main["break_even"] = crossing(*[x["effects"]["check-auto"]["net"] for x in report.values()])
    timing = {}
    for at64, group in [(True,"by64"), (False,"later")]:
        def subset(mode):
            return [r for r in data[mode]["relapse"] if (r["split"][2] <= 64) == at64]
        timing[group] = {m:compare(subset(m), subset("check"))[0] for m in ("auto","neutral")}
    check(sum(r["auto"]["net"] for r in timing.values()) == sum(diff["relapse"]), "subgroups")
    # Exploratory replication of T7's post-recurrence accounting.
    after = {m:sum(sum(r["steps"][r["split"][2]-1:]) for r in pair["relapse"])
             for m, pair in data.items()}
    return dict(main=main, conditions=report, relapse=timing, posthoc_after_relapse=after)


def summarize():
    seeds = samples()
    return {r:summarize_role(audited(r, seeds)) for r in ROLES}


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name != "archive.json" and "__pycache__" not in p.parts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    archive = ROOT / "archive.json"
    summary = ROOT / "summary.json"
    if not args.seal:
        check(load(archive) == manifest(), "archive differs")
    result = summarize()
    if args.seal:
        dump(summary, result)
        dump(archive, manifest())
    check(load(summary) == result, "summary differs")
    for role, info in result.items():
        print(role, info["main"])
        for kind, d in info["conditions"].items():
            print(kind, d["effects"]["check-auto"]["mean"],
                  sum(row["errors"] for row in d["scores"].values()), "errors")
