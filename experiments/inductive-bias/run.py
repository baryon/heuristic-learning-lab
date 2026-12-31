"""Paired comparison of priors. Execute from anywhere with python3 -ISB run.py."""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RACKS = HERE.parent / "transfer" / "racks"
FIRST = {"standard": 2138473443, "stress": 2138474443}
RATIOS = {"v2": (1, 0), "s90": (9, 1), "s50": (1, 1), "s10": (1, 9), "p100": (0, 1)}
STRATEGIES = ["v1", *RATIOS]
N = 1000


def load(relpath):
    path = RACKS / relpath
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


judge = load("task/judge.py")
v1 = load("study/versions/v1.py")
v2 = load("study/versions/v2.py")


def count_partitions(pairs):
    # Same public cut rule as task.json. No game object or seed enters the prior.
    triples = [(x, y, 12-x-y) for x in range(2, 9) for y in range(2, 11-x)]
    doubles = [(x, 12-x) for x in range(2, 11)]
    weights = {(): 1}
    for part in range(5):
        cuts = doubles if part < pairs else triples
        expanded = Counter()
        for items, count in weights.items():
            for cut in cuts:
                expanded[tuple(sorted(items + cut, reverse=True))] += count
        weights = expanded
    return dict(weights)


S, P = v2.prior(), count_partitions(3)
assert S == count_partitions(0)
assert sum(S.values()) == 28**5 and sum(P.values()) == 9**3 * 28**2


def mixture(a, b):
    if a == 0 or b == 0:
        return S if a else P
    # Integer scaling: the marginal prior masses on the two families are a:b.
    ns, np = sum(S.values()), sum(P.values())
    result = {k: a * np * w for k, w in S.items()}
    result.update({k: b * ns * w for k, w in P.items()})
    return result


PRIORS = {k: mixture(*v) for k, v in RATIOS.items()}


def choose(rgb, mixed, elapsed):
    # V2 multiplies by the number of matching pieces. In a mixture the
    # corresponding draw denominators differ. Clear them BEFORE that update.
    if mixed and elapsed < 12:
        common = math.lcm(15 - elapsed, 12 - elapsed)
        v2.weights = {items: w * (common // len(items)) for items, w in v2.weights.items()}
    action, _ = v2.decide(rgb)
    if not v2.weights and action != v1.decide(rgb)[0]:
        raise ValueError("fallback disagrees with V1")
    return action


def play(seq, policy):
    game = judge.Game(seq)
    first_zero = 0
    if policy != "v1":
        v2.weights = PRIORS[policy]
        mixed = all(RATIOS[policy])
    for elapsed in range(15):
        rgb = game.image()
        if policy == "v1":
            action = v1.decide(rgb)[0]
        else:
            action = choose(rgb, mixed, elapsed)
            if not v2.weights and not first_zero:
                first_zero = elapsed + 1
        game.step(action)
        if game.status != "playing":
            return game.score, first_zero
    raise ValueError("unexpected unfinished episode")


def execute(case):
    variant, seed = case
    original = judge.make(seed, variant)
    row = {"group": variant, "seed": seed}
    for policy in STRATEGIES:
        score, first_zero = play(original.sequence, policy)
        row[policy] = score
        if policy != "v1":
            row[policy + "_zero"] = first_zero
            if (policy not in ("v2", "p100") or
                (policy == "v2") == (variant == "standard")) and first_zero:
                raise ValueError(f"true sequence ruled out by {policy}")
    if v2.possible.cache_info().currsize > 350000:
        v2.possible.cache_clear()
    return row


def old_ids():
    names = ("train", "confirm-1", "confirm-2", "validation", "test", "stress")
    pairs = []
    for name in names:
        f = RACKS / "study" / "cases" / (name + ".json")
        pairs.extend(json.loads(f.read_text())["pairs"])
    for samples in json.loads((RACKS / "ablation/cases.json").read_text())["samples"].values():
        pairs.extend(samples)
    return {case_id for _, case_id in pairs}


def sample(known):
    case_digest = hashlib.sha256(("\n".join(sorted(known))+"\n").encode()).hexdigest()
    if case_digest != "e58b5f345b8eb02b0e0d7facc42428bafb1e38b395708cc5a7d6bf3603e44995":
        raise ValueError("expected the original 1,660 T1 sequences")
    cases = []
    for variant, seed in FIRST.items():
        count = 0
        while count < N:
            case_id = judge.make(seed, variant).case_id
            if case_id not in known:
                cases.append((variant, seed))
                known.add(case_id)
                count += 1
            seed += 1
    return cases


def compare(rows, new, old):
    n = len(rows)
    changes = [int(row[new] == 60) - int(row[old] == 60) for row in rows]
    u, d = changes.count(1), changes.count(-1)
    delta = (u-d)/n
    error = 1.96 * math.sqrt((u+d - n*delta**2) / (n*(n-1)))
    p = min(1, 2*sum(math.comb(u+d, i) for i in range(min(u,d)+1)) / 2**(u+d))
    return dict(new=new, old=old, gain=u, loss=d, net=u-d, delta_pp=round(100*delta, 3),
                ci95_pp=[round(100*x, 3) for x in (delta-error, delta+error)], p_exact=p)


def summarize(records):
    out = {}
    for variant in FIRST:
        rows = [r for r in records if r["group"] == variant]
        if len(rows) != N:
            raise ValueError("incorrect sample size")
        primary = ("s90", "s10") if variant == "standard" else ("s10", "s90")
        pure = ("v2", "p100") if variant == "standard" else ("p100", "v2")
        out[variant] = {
            "n": len(rows),
            "wins": {k: sum(r[k] == 60 for r in rows) for k in STRATEGIES},
            "zero_cases": {k: sum(r[k+"_zero"] > 0 for r in rows) for k in RATIOS},
            "primary": compare(rows, *primary),
            "pure": compare(rows, *pure),
            "versus_v1": [compare(rows, k, "v1") for k in RATIOS],
        }
    low, high = sorted((x["primary"] for x in out.values()), key=lambda c: c["p_exact"])
    low["p_holm"] = min(1, 2*low["p_exact"])
    high["p_holm"] = max(low["p_holm"], high["p_exact"])
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="replay all policies and check saved rows")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    cases = sample(old_ids())
    with (HERE / "cases.csv").open(newline="") as f:
        rows = [{k: v if k == "group" else int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    if [(r["group"],r["seed"]) for r in rows] != cases:
        raise ValueError("sampling mismatch")
    if summarize(rows) != json.loads((HERE / "summary.json").read_text()):
        raise ValueError("summary mismatch")
    if args.run:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            for saved, fresh in zip(rows, pool.map(execute, cases, chunksize=10), strict=True):
                if saved != fresh:
                    raise ValueError(f"result mismatch: {saved} != {fresh}")
    print(f"{len(cases)} sequences, {len(cases)*len(STRATEGIES)} scores verified"
          + (" including all RGB reruns" if args.run else " from archived rows"))


if __name__ == "__main__":
    main()
