"""Post-study comparison on fresh sequences. Default is read-only verification."""
import argparse
import csv
import math
import secrets
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / ".agents/skills/learn-observable-task/scripts"))
from lab import Study, archive_hashes, now, read_rows, require
from metrics import describe, paired
from run import dump, episode, load, sha

STUDY = HERE / "racks/study"
VERSIONS = ("v0", "v1", "v2")
GROUPS = ("standard", "stress")
N = 500


def draw(study):
    seeds, cases = study.seeds.copy(), study.used.copy()
    samples = {}
    for group in GROUPS:
        pairs = []
        while len(pairs) < N:
            seed = secrets.randbits(63)
            identity = study.judge().make(seed, group).case_id
            if seed in seeds or identity in cases:
                continue
            seeds.add(seed)
            cases.add(identity)
            pairs.append([seed, identity])
        samples[group] = pairs
    return samples


def evaluate(study, folder, group, pairs, version, rerun):
    path = folder / f"{group}.{version}.csv"
    if not path.exists() or rerun:
        rows, times = [], []
        start = time.monotonic()
        for seed, identity in pairs:
            row, elapsed = episode(study.judge(), study.policy(version), seed, group)
            require(row["case"] == identity, "changed sequence")
            rows.append(row)
            times.extend(elapsed)
        if rerun:
            original = read_rows(path)
            for row, ref in zip(rows, original):
                row["mode"] = ref["mode"]
            require(rows == original, f"trajectory mismatch: {path}")
        else:
            times.sort()
            perf = {f"p{p}_us": times[math.ceil(p*len(times)/100)-1] if times else None
                    for p in (50, 95)}
            dump(path.with_suffix(".json"), dict(perf, seconds=round(time.monotonic()-start, 3)))
            tmp = path.with_suffix(".part")
            with tmp.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            tmp.replace(path)
    rows = read_rows(path)
    require([[r["seed"], r["case"]] for r in rows] == pairs, "sample mismatch")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", type=Path, default=HERE / "racks/ablation")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--draw", action="store_true", help="start or resume a separate comparison")
    mode.add_argument("--rerun", action="store_true")
    args = cli.parse_args()
    folder = args.folder
    study = Study(STUDY, verify=True)
    require(archive_hashes(STUDY) == load(STUDY / "archive.json"), "source data changed")
    versions = {v: sha(study.policy(v)) for v in VERSIONS}
    case_file = folder / "cases.json"
    if args.draw:
        folder.mkdir(parents=True, exist_ok=True)
        require(not (folder / "archive.json").exists(), "already complete")
        if not case_file.exists():
            dump(case_file, {"time": now(), "versions": versions, "samples": draw(study)})
    else:
        require(archive_hashes(folder) == load(folder / "archive.json"), "archive changed")
    plan = load(case_file)
    require(plan["versions"] == versions, "ablation versions differ")
    summary = {}
    for group in GROUPS:
        pairs = plan["samples"][group]
        require(len(pairs) == N, "wrong count")
        for seed, identity in pairs:
            require(identity not in study.used and seed not in study.seeds, "case repeated")
            study.used.add(identity)
            study.seeds.add(seed)
        rows = {}
        for v in VERSIONS:
            rows[v] = evaluate(study, folder, group, pairs, v, args.rerun)
            print(group, v, describe(rows[v])["wins"], flush=True)
        summary[group] = {v: describe(rows[v]) for v in VERSIONS}
        for a, b in zip(VERSIONS, VERSIONS[1:]):
            summary[group][a + "_to_" + b] = paired(rows[a], rows[b])
    if args.draw:
        dump(folder / "summary.json", summary)
        dump(folder / "archive.json", archive_hashes(folder))
    else:
        require(load(folder / "summary.json") == summary, "ablation summary mismatch")


if __name__ == "__main__":
    main()
