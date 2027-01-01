"""Verify the published T31 water audit using Python 3.10+ and a C++17 compiler.

Run from a trusted checkout: python3 -ISB docs/audits/T30-T35/check_water.py
"""
import csv
import importlib.util
import os
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHOD = HERE.parents[2] / "experiments/method"
# rows, unwinnable at start, G0/G1 wins, G0/G1 losses of feasibility on days 1-8
EXPECTED = {
    ("old", "standard"): (300, 3, 247, 245, 37, 40),
    ("old", "stress"): (100, 14, 32, 32, 49, 47),
    ("new", "standard"): (100, 1, 87, 85, 10, 13),
    ("new", "stress"): (100, 21, 35, 36, 43, 41),
}


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def state(game):
    water = sum(q * 8**i for i, q in enumerate(game.stock))
    served = sum(min(2, q) * 3**i for i, q in enumerate(game.served))
    return water, served, game.score


def replay(row, judge, policies):
    seed = int(row["seed_text"].removeprefix("s"))
    variant = row["variant"]
    game = judge.make(seed, variant)
    data = [x for group in (game.routes, game.orders) for item in group for x in item]
    for tag, policy in policies.items():
        game = judge.make(seed, variant)
        data.extend(state(game))
        actions = row[tag + "_actions_day_1_to_12"].split()
        if len(actions) != 12:
            raise ValueError((seed, tag, "action count"))
        for day, action in enumerate(actions, 1):
            actual, _ = policy.decide(game.image())
            if actual != int(action):
                raise ValueError((seed, tag, "action mismatch", day))
            game.step(actual)
            data.extend(state(game))
        if game.score != int(row[tag + "_policy_score"]):
            raise ValueError((seed, tag, "score"))
    return " ".join(map(str, data))


def oracle(exe, lines):
    text = str(len(lines)) + "\n" + "\n".join(lines) + "\n"
    result = subprocess.run([exe], input=text, text=True, check=True, stdout=subprocess.PIPE)
    return [list(map(int, line.split())) for line in result.stdout.splitlines()]


def check_curve(row, tag, curve):
    if (len(curve) != 13 or curve != sorted(curve, reverse=True)
            or curve[0] != int(row["oracle_best_score"])
            or curve[-1] != int(row[tag + "_policy_score"])):
        raise ValueError((row["seed_text"], tag, "score bounds"))
    at = next((i for i, x in enumerate(curve) if x < 81), None)
    expected = ("won" if at is None else str(at), str(curve[at-1]) if at else "",
                str(curve[at]) if at is not None else "")
    fields = ("first_unwinnable_after_action_1based", "best_score_before", "best_score_after")
    if tuple(row[tag + "_" + f] for f in fields) != expected:
        raise ValueError((row["seed_text"], tag, "first loss of feasibility", expected))
    return at


def main():
    with (HERE / "T31-water-diagnosis.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    keys = {(r["sample"], r["variant"], int(r["index_0based"])) for r in rows}
    if (len(rows) != 600 or len({int(r["seed_text"][1:]) for r in rows}) != 600
            or keys != {(s, v, i) for (s, v), e in EXPECTED.items() for i in range(e[0])}):
        raise ValueError("Unexpected samples, indices or duplicate seeds")
    judge = load(METHOD / "tasks/1/judge.py")
    policies = {g: load(METHOD / f"exports/1{g}/play-delta-water-pacts/scripts/policy.py")
                for g in ("G0", "G1")}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        exe = Path(tmp) / "oracle"
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3",
                        HERE / "water_oracle.cpp", "-o", exe], check=True)
        jobs = []
        for i in range(0, len(rows), 25):
            chunk = [replay(r, judge, policies) for r in rows[i:i+25]]
            jobs.append(pool.submit(oracle, exe, chunk))
        results = [z for job in jobs for z in job.result()]

    counts = {k: Counter() for k in EXPECTED}
    for row, z in zip(rows, results, strict=True):
        c = counts[row["sample"], row["variant"]]
        c["rows"] += 1
        c["impossible"] += z[0] < 81
        for tag, curve in (("G0", z[:13]), ("G1", z[13:])):
            at = check_curve(row, tag, curve)
            c[tag] += at is None
            c[tag + "_early"] += at is not None and 1 <= at <= 8
    for key, c in counts.items():
        if tuple(c[k] for k in ("rows", "impossible", "G0", "G1", "G0_early", "G1_early")) != EXPECTED[key]:
            raise ValueError((key, c))
        print(*key, dict(c))
    print("OK: 600 cases, 1200 policy traces, 14400 actions")


if __name__ == "__main__":
    main()
