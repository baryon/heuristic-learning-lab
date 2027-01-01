"""Recheck the two blind sets. No sampling, fitting, policy selection or file changes."""
import argparse
import ast
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / ".agents/skills"
LAB = ROOT / "experiments"
WATER, HALLS = LAB / "adaptive", LAB / "crossover"
RUN = runpy.run_path(str(SKILLS / "learn-observable-task/scripts/run.py"))
MODES = ("stress", "standard")
WATER_CODE = {
    "g0": LAB / "method/exports/1G0/play-delta-water-pacts/scripts/policy.py",
    "v0": SKILLS / "play-delta-water-pacts/scripts/policy.py",
}
HALLS_CODE = {
    "base": HALLS / "task/baseline.py",
    "Bv0": SKILLS / "play-twin-halls/scripts/policy.py",
    "Cv0": HALLS / "control/play-twin-halls/scripts/policy.py",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def weights():
    tree = ast.parse(WATER_CODE["v0"].read_bytes())
    rows, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "COEFFICIENTS"]
    fit = [json.loads(line) for line in (WATER / "model.jsonl").read_bytes().splitlines()]
    require([x["days"] for x in fit] == list(range(1, 10)), "horizons")
    for row, original in zip(rows, fit[1:], strict=True):
        require(len(row) == 176 and list(row) == original["weights"], "weights")
    return sum(map(len, rows))


def load_study(folder, codes, task_dir, expected):
    task = RUN["load_task"](task_dir)
    receipt = read(folder / "receipts/freeze.json")
    for name, sha in receipt["files"].items():
        require(digest(ROOT / name) == sha, name)
    freeze = read(folder / "freeze.json")
    blind_path = folder / "cases/blind.json"
    blind = read(blind_path)
    require(receipt["time"] < blind["time"], "local freeze order")
    cases = blind["games"]
    require(Counter(g[0] for g in cases) == dict.fromkeys(MODES, 300), "blind split")
    all_games = [g for path in (folder / "cases").glob("*.json") for g in read(path)["games"]]
    require(len(all_games) == len({s for _, s, _ in all_games}) ==
            len({c for _, _, c in all_games}) == expected, "within-study overlap")
    for variant, seed, key in all_games:
        require(task.make(seed, variant).case_id == key, (folder, seed))
    if folder == HALLS:
        calibration = {task.make(s, v).case_id for s in range(100) for v in MODES}
        require(all(s >= 100 and c not in calibration for _, s, c in all_games), "calibration")
    raw, key, hashes = (("runs", "data", "sources") if folder == WATER
                        else ("results", "records", "hashes"))
    require(set(freeze["blind"]) == set(codes), "frozen arms")
    rows = {}
    for name, path in codes.items():
        archive = read(folder / raw / "blind" / (name + ".json"))
        require(archive["source"] == digest(path) == freeze[hashes][name], path)
        require(archive["cases"] == digest(blind_path) and archive["time"] >= blind["time"], name)
        rows[name] = archive[key]
        for (mode, _, _), r in zip(cases, rows[name], strict=True):
            require(r["variant"] == mode and r["status"] in ("won", "lost")
                    and len(r["actions"]) == r["steps"], (name, mode))
    return task, cases, rows


def ledger(folder, codes):
    """Reconcile all archived results and the observed promotion and selection paths."""
    water_run = folder == WATER
    sources = dict(codes)
    arms = [""] if water_run else ["B", "C"]
    base = "g0" if water_run else "base"
    rounds = 5 if water_run else 2
    for arm in arms:
        for n in range(1, rounds + 1):
            tag = f"v{n}"
            sources[arm + tag] = (folder / tag / "policy.py" if water_run else
                                  folder / "records" / arm / (tag + ".py"))
    fmt = "runs" if water_run else "results"
    report = read(folder / "summary.json")
    scores = {}
    total = steps = wins = 0
    for path in sorted((folder / fmt).glob("*/*.json")):
        group, name = path.parent.name, path.stem
        raw = read(path)
        source = sources[name]
        split = folder / "cases" / (group + ".json")
        require(raw["source"] == digest(source) and raw["cases"] == digest(split), path)
        rows = raw["data" if water_run else "records"]
        for (mode, _, _), r in zip(read(split)["games"], rows, strict=True):
            require(r["variant"] == mode and r["mode"] == "seccomp" and r["status"] in ("won", "lost")
                    and r["steps"] == len(r["actions"]) == len(r["us"])
                    and 0 < r["peak_kib"] <= 131072 and max(r["us"]) <= 2000000, path)
            wins += r["status"] == "won"
            steps += r["steps"]
            total += 1
        times = sorted(t for r in rows for t in r["us"])
        require(times[(95 * len(times) - 1) // 100] <= 100000 and source.stat().st_size + 50000 <= 524288, path)
        scores[group, name] = {}
        for mode in MODES:
            col = [r for r in rows if r["variant"] == mode]
            val = [sum(r["status"] == "won" for r in col), sum(r["score"] for r in col)]
            require(val == report["runs"][group][name]["outcome"][mode], path)
            scores[group, name][mode] = val

    train = lambda v: scores["train", v]
    valid = lambda v: scores["valid", v]
    promoted, selected = [], []
    for arm in arms:
        first = parent = arm + "v0"
        for n in range(1, rounds + 1):
            child = arm + f"v{n}"
            batch = "confirm" + str(n)
            better = (train(child)["stress"] > train(parent)["stress"]
                      and train(child)["standard"][0] >= train(parent)["standard"][0] - 1
                      and scores[batch, child]["stress"] > scores[batch, parent]["stress"])
            decision = read(folder / child / "decision.json" if water_run else
                            folder / "decisions" / f"{arm}{n}.json")
            require((decision["parent"], decision["promoted"]) == (parent, better), child)
            if better:
                promoted.append(child)
                parent = child
        eligible = [v for v in dict.fromkeys([first, parent])
                    if valid(v)["stress"][0] >= valid(base)["stress"][0] + 2
                    and all(f(v)["standard"][0] >= f(base)["standard"][0] - 1 for f in (train, valid))]
        best = max(eligible, key=lambda v: valid(v)["stress"] + valid(v)["standard"], default=base)
        frozen = read(folder / "freeze.json")["selected"]
        require(best == (frozen if water_run else frozen[arm]), ("selected", best))
        selected.append(best)
    require((total, steps) == ((2500, 30000) if water_run else (3040, 48392)), fmt)
    return dict(episodes=total, steps=steps, wins=wins, promoted=promoted, selected=selected)


def replay(task, cases, rows, codes, jobs):
    # Original runner. Each episode starts a fresh restricted worker.
    def check_one(item):
        name, i = item
        mode, seed, case_id = cases[i]
        frames = []
        actual, _ = RUN["episode"](task, codes[name], seed, mode, frames)
        r = rows[name][i]
        require(actual["case"] == case_id and actual["mode"] == "seccomp" and
                all(actual[k] == r[k] for k in ("mode", "score", "steps", "status", "trace"))
                and [f[1] for f in frames] == r["actions"], (name, i, actual["status"]))
        return actual["steps"]

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        steps = list(pool.map(check_one, ((n, i) for n in codes for i in range(len(cases)))))
    return {"episodes": len(steps), "steps": sum(steps)}


def paired(left, right):
    pairs = list(zip(left, right, strict=True))
    d = [(b["status"] == "won") - (a["status"] == "won") for a, b in pairs]
    scores = [b["score"] - a["score"] for a, b in pairs]
    rng = random.Random(3601)
    dist = sorted(sum(rng.choices(d, k=len(d))) for _ in range(10000)) if any(d) else [0] * 10000
    return dict(wins=[sum(r["status"] == "won" for r in col) for col in (left, right)],
                gains=d.count(1), losses=d.count(-1), net=sum(d),
                ci95_pp=[round(dist[i] * 100 / len(d), 2) for i in (249, 9749)],
                actions_changed=sum(a["actions"] != b["actions"] for a, b in pairs),
                score_net=sum(scores), score_net_same_outcome=sum(s for s, w in zip(scores, d) if not w))


def check_water_bounds(task, cases, rows, jobs):
    # Reuse the earlier hindsight solver only after all programs are fixed.
    prior = ROOT / "docs/audits/T30-T35"
    helpers = runpy.run_path(str(prior / "check_water.py"))
    lines = []
    for i, (mode, seed, _) in enumerate(cases):
        game = task.make(seed, mode)
        parts = [v for group in (game.routes, game.orders) for row in group for v in row]
        for k in WATER_CODE:
            game = task.make(seed, mode)
            parts.extend(helpers["state"](game))
            for action in rows[k][i]["actions"]:
                game.step(action)
                parts.extend(helpers["state"](game))
        lines.append(" ".join(map(str, parts)))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "oracle"
        subprocess.run(["c++", "-std=c++17", "-O3", prior / "water_oracle.cpp", "-o", exe], check=True)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            parts = list(pool.map(lambda j: helpers["oracle"](exe, lines[j::jobs]), range(jobs)))
    bounds = read(WATER / "bounds.json")
    for i, b in enumerate(bounds):
        require(parts[i % jobs][i // jobs] == b["g0"] + b["v0"], ("water oracle", i))
    return 2 * len(bounds)


def water(cases, rows):
    bounds = read(WATER / "bounds.json")
    require(len(bounds) == len(cases), "water bounds")
    out = {"parameters": weights()}
    for mode in MODES:
        ids = [i for i, g in enumerate(cases) if g[0] == mode]
        cols = [[rows[k][i] for i in ids] for k in WATER_CODE]
        chart = paired(*cols)
        missed = early = impossible = both_missed = 0
        for i in ids:
            b = bounds[i]
            require(b["index"] == i and b["variant"] == mode and b["v0"][0] == b["g0"][0], i)
            for k in WATER_CODE:
                require(len(b[k]) == 13 and b[k] == sorted(b[k], reverse=True) and
                        b[k][-1] == rows[k][i]["score"], (i, k))
            if b["v0"][0] < 81:
                impossible += 1
            elif b["v0"][-1] < 81:
                missed += 1
                early += b["v0"][8] < 81
                both_missed += b["g0"][-1] < 81
        chart.update(impossible=impossible, v0_missed=missed, early=early, both_missed=both_missed)
        out[mode] = chart
    return out


# A bit at index m signifies one attainable stamp subset m at a location pair.
# Collecting stamp k moves just the subsets missing k to index m + 2**k.
MISSING = [sum(1 << m for m in range(4096) if not m & (1 << k)) for k in range(12)]
COUNTS = [sum(1 << m for m in range(4096) if m.bit_count() == n) for n in range(13)]


def hall(layout, offset):
    require(len(layout) == 25 and layout[12] == "@" and layout.count("*") == 6, layout)
    moves, stamps = [], {}
    for p, cell in enumerate(layout):
        if cell == "*":
            stamps[p] = offset + len(stamps)
        y, x = divmod(p, 5)
        moves.append(tuple(u + 5*v if 0 <= u < 5 and 0 <= v < 5 and layout[u + 5*v] != "#" else p
                           for u, v in ((x, y-1), (x+1, y), (x, y+1), (x-1, y))))
    return moves, stamps


def maximum(layout):
    _, left, right = layout.split("/")
    a, seen_a = hall(left, 0)
    b, seen_b = hall(right, 6)
    states = {(12, 12): 1}
    for _ in range(16):
        layer = defaultdict(int)
        for (x, y), bits in states.items():
            for dest in zip(a[x], b[y]):
                layer[dest] |= bits
        for (x, y), bits in layer.items():
            for k in (seen_a.get(x), seen_b.get(y)):
                if k is not None:
                    missing = bits & MISSING[k]
                    bits = (bits ^ missing) | (missing << (1 << k))
            if bits & COUNTS[12]:
                return 12
            layer[x, y] = bits
        states = layer
    union = 0
    for bits in states.values():
        union |= bits
    return max(n for n, mask in enumerate(COUNTS) if union & mask)


def halls(task, cases, rows):
    cert = read(HALLS / "maxima.json")["blind"]
    counts = {m: Counter() for m in MODES}
    for i, ((mode, seed, key), c) in enumerate(zip(cases, cert, strict=True)):
        n = maximum(key)
        counts[mode][n] += 1
        game = task.make(seed, mode)
        for action in c["path"]:
            game.step(action)
        require(n == c["maximum"] and game.score == n * 100 // 12 and
                game.status == ("won" if n >= 11 else "lost"), ("witness", i))
        for k in ("Bv0", "Cv0"):
            r = rows[k][i]
            require((r["score"], r["status"]) == (game.score, game.status), (k, i))
    out = {}
    for mode in MODES:
        base, b, c = [[r for r in rows[k] if r["variant"] == mode] for k in HALLS_CODE]
        out[mode] = dict(maxima=dict(counts[mode]), B_vs_base=paired(base, b), B_vs_C=paired(c, b))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="also rerun all 3,000 blind episodes on Linux")
    parser.add_argument("--water-bounds", action="store_true", help="recompute water curves with C++17")
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 17))
    args = parser.parse_args()
    results = {}
    for label, folder, codes, task_dir, total in (
        ("T36", WATER, WATER_CODE, LAB / "method/tasks/1", 970),
        ("T37", HALLS, HALLS_CODE, HALLS / "task", 880),
    ):
        task, cases, rows = load_study(folder, codes, task_dir, total)
        results[label] = water(cases, rows) if folder == WATER else halls(task, cases, rows)
        results[label]["archive"] = ledger(folder, codes)
        if args.water_bounds and folder == WATER:
            results[label]["curves"] = check_water_bounds(task, cases, rows, args.jobs)
        if args.replay:
            results[label]["replayed"] = replay(task, cases, rows, codes, args.jobs)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
