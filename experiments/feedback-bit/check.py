"""Compare two one-bit selection rules on fresh, disjoint blocks of shelf sequences."""
import argparse
import csv
import importlib.util
import io
import json
from concurrent.futures import ProcessPoolExecutor
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "inductive-bias"
spec = importlib.util.spec_from_file_location("prior", BASE / "run.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)

FIRST = {"standard": 2138500000, "stress": 2138600000}
PAIRS = {"pure": ("v2", "p100"), "mixed": ("s90", "s10")}
N = 100
DEV, TEST = 4, 10
WIDTH = DEV + TEST
OUTPUT = HERE / "cases.csv"


def schedule():
    used = study.old_ids()
    for group, seed in study.sample(used):
        # sample() has already added each generated case to used.
        if study.judge.make(seed, group).case_id not in used:
            raise ValueError("Missing exclusion")
    if len(used) != 3660:
        raise ValueError("Unexpected size of previous studies")
    for group, seed in FIRST.items():
        for i in range(N*WIDTH):
            while True:
                key = study.judge.make(seed, group).case_id
                seed += 1
                if key not in used:
                    break
            used.add(key)
            yield group, i // WIDTH, i % WIDTH, seed-1


def run(key):
    group, block, slot, seed = key
    row = dict(group=group, block=block, slot=slot, seed=seed)
    sequence = study.judge.make(seed, group).sequence
    for a, b in PAIRS.values():
        for p in (a, b):
            game = study.judge.Game(sequence)
            study.v2.weights = study.PRIORS[p]
            seen = 0
            while game.status == "playing":
                frame = game.image()
                choice = study.choose(frame, all(study.RATIOS[p]), seen)
                seen += 1
                game.step(choice)
            if game.status not in ("won", "lost"):
                raise ValueError("Unexpected terminal state")
            row[p] = int(game.status == "won")
            row[p+"_frames"] = seen
    if study.v2.possible.cache_info().currsize > 350000:
        study.v2.possible.cache_clear()
    return row


def win_rule(bits, tie):
    x, y = map(sum, zip(*bits))
    return int(y > x) if y != x else tie


def frame_rule(bits):
    return int(not any(x or y for x, y in bits))


def freeze(rows, pair, block):
    # Only four episodes, two candidate policies, one bit per run per rule.
    left, right = pair
    outcomes = [(r[left], r[right]) for r in rows]
    frames = [(r[left+"_frames"] >= 13, r[right+"_frames"] >= 13) for r in rows]
    return win_rule(outcomes, block % 2), frame_rule(frames)


def compare(batches, test_group, dev_group, pair):
    picks = []
    paired = []
    w = f = up = down = left_total = right_total = 0
    for block in range(N):
        win, frame = freeze(batches[dev_group,block][:DEV], pair, block)
        picks.append((win,frame))
        changes = []
        for row in batches[test_group,block][DEV:]:
            left_total += row[pair[0]]
            right_total += row[pair[1]]
            w += row[pair[win]]
            f += row[pair[frame]]
            changes.append(row[pair[frame]] - row[pair[win]])
        paired.append(100 * mean(changes))
        up += changes.count(1)
        down += changes.count(-1)
    if f - w != up - down:
        raise ValueError("discordant counts do not match scores")
    center = mean(paired)
    radius = 1.984216952 * stdev(paired) / sqrt(N)
    return dict(n=N*TEST, dev_group=dev_group, test_group=test_group,
                fixed_wins={pair[0]:left_total, pair[1]:right_total},
                win_rule_wins=w, frame_rule_wins=f, gain=up, loss=down,
                delta_pp=round(center,3), ci95_pp=[round(center-radius,3),round(center+radius,3)],
                win_matching=sum(i==int(test_group=="stress") for i,j in picks),
                frame_matching=sum(j==int(test_group=="stress") for i,j in picks))


def summarize(rows):
    batches = {}
    for r in rows:
        for pair in PAIRS.values():
            for p in pair:
                count = r[p+"_frames"]
                if not (1 <= count <= (15 if r["group"] == "standard" else 12)):
                    raise ValueError("Invalid frame count")
                if r[p] not in (0,1) or (r[p] and count != (15 if r["group"]=="standard" else 12)):
                    raise ValueError("Invalid outcome")
        batches.setdefault((r["group"], r["block"]), []).append(r)
    return {name: [compare(batches, test, dev, pair) for test in FIRST for dev in FIRST]
            for name,pair in PAIRS.items()}


def generate(jobs):
    # Gather frozen candidate outcomes for counterfactual scoring. Select using only DEV.
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run, schedule(), chunksize=10))
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="also recompute all RGB decisions")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--create", action="store_true", help="create new archives only if absent")
    args = parser.parse_args()
    summary_path = HERE / "summary.json"
    if args.create:
        if summary_path.exists() or OUTPUT.exists():
            raise FileExistsError("Refusing to overwrite archived results")
        OUTPUT.write_text(generate(args.jobs))
    with OUTPUT.open(newline="") as f:
        rows = [{k:(v if k=="group" else int(v)) for k,v in r.items()} for r in csv.DictReader(f)]
    if [(r["group"],r["block"],r["slot"],r["seed"]) for r in rows] != list(schedule()):
        raise ValueError("Sample mismatch")
    result = summarize(rows)
    if args.create:
        summary_path.write_text(json.dumps(result, indent=2)+"\n")
    if json.loads(summary_path.read_text()) != result:
        raise ValueError("Summary mismatch")
    if args.run and generate(args.jobs) != OUTPUT.read_text():
        raise ValueError("RGB replay mismatch")
    print(f"{len(rows)} sequences, {len(rows)*4} runs, paired summaries verified.")
