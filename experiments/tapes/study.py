"""Measure exactly how many fixed position-dependent layouts fit two readouts."""
import argparse
import csv
import io
import itertools
import json
import random
import secrets
import statistics
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
T9 = ROOT.parent / "cabinet"
N = 4096
TOOLS = "01234"
PLANS = {r:T9/"record"/f"{r}-plan1.json" for r in "BC"}
PERMS = list(itertools.permutations(range(5)))
FULL = (1 << (len(PERMS)**2)) - 1


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode()


def write(path, body):
    with path.open("xb") as stream:
        stream.write(body)


def load(path):
    return json.loads(path.read_bytes())


def plans():
    result = {}
    for role, path in PLANS.items():
        q = load(path)["queries"]
        result[role] = tuple(a["tape"] for a in q)
        check(len(q) == 2 and all(len(a["tape"]) == 8 for a in q), "budget mismatch")
        for a, start in zip(q, ("33", "44"), strict=True):
            check(a["tape"].startswith(start), "prefix mismatch")
            for key, rule in [("h", "F"), ("r", "L")]:
                check(a[key] == readout(a["tape"], rule), role)
    return result


def readout(tape, rule):
    order = list(TOOLS)
    values = ""
    for x in tape:
        i = order.index(x)
        values += str(i)
        order.insert(0 if rule == "F" else max(0, i-2), order.pop(i))
    return values


def transitions(depth):
    # Each bit identifies one pair of permutations. Each permutation lists
    # old slots in their new left-to-right order.
    maps = [[0]*5 for _ in range(5)]
    for j, pair in enumerate(itertools.product(PERMS, repeat=2)):
        for dest, origin in enumerate(pair[depth-3]):
            maps[dest][origin] |= 1 << j
    return maps


MAPS = {j:transitions(j) for j in (3, 4)}


def combine(tools, masks):
    return tuple((a&masks[0]) | (b&masks[1]) | (c&masks[2]) | (d&masks[3]) | (e&masks[4])
                 for a,b,c,d,e in tools)


def compatible(tapes, truth):
    # row[position][tool] identifies all candidates with that occupant.
    # An inconsistent bit can never come back, so transitions need only
    # use the observed slot, which all remaining candidates agree on.
    live = FULL
    for tape in tapes:
        row = [tuple(FULL if i == j else 0 for j in range(5)) for i in range(5)]
        for step, (x, j) in enumerate(zip(map(int,tape),map(int,readout(tape,truth))),1):
            live &= row[j][x]
            if step == len(tape):
                break
            if j <= 2:
                row.insert(0, row.pop(j))
            else:
                tools = list(zip(*row))
                row = [combine(tools, m) for m in MAPS[j]]
    return live.bit_count()


def measure(tapes):
    f, l = ("".join(readout(t, rule) for t in tapes) for rule in ("F","L"))
    diffs = [i for i,(a,b) in enumerate(zip(f,l,strict=True),1) if a != b]
    res = {r:compatible(tapes,r) for r in ("F","L")}
    check(min(res.values()) >= 1, "lost generating hypothesis")
    return dict(first=diffs[0] if diffs else 0, different=len(diffs), **res)


def describe(pair):
    prefixes = {str(n*2):measure(tuple(t[:n] for t in pair)) for n in range(2,9)}
    deleted = []
    for i in range(16):
        row = list(pair)
        j, k = divmod(i,8)
        row[j] = row[j][:k]+row[j][k+1:]
        deleted.append(measure(row))
    return dict(tapes=list(pair), prefixes=prefixes, deletions=deleted)


def sample(seed):
    rng = random.Random(seed)
    for i in range(N):
        pair = tuple("".join(rng.choices(TOOLS,k=8)) for _ in range(2))
        fixed = ("33"+pair[0][2:], "44"+pair[1][2:])
        for kind, tapes in (("uniform",pair), ("prefix",fixed)):
            yield dict(i=i,kind=kind,tape1=tapes[0],tape2=tapes[1],**measure(tapes))


def summary(rows):
    def stats(key):
        values = sorted(r[key] for r in rows)
        return dict(unique=values.count(1), quartiles=statistics.quantiles(values,n=4,method="inclusive"),
                    maximum=values[-1], mean=statistics.mean(values))
    first = [r["first"] for r in rows if r["first"]]
    return dict(n=len(rows), distinguish=len(first), first_median=statistics.median(first),
                differences=statistics.mean(r["different"] for r in rows),
                F=stats("F"), L=stats("L"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inputs():
    return {str(p.relative_to(ROOT.parents[1])):digest(p)
            for p in (ROOT/"protocol.md", ROOT/"study.py", *PLANS.values(), T9/"history.csv")}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def run(create):
    if create:
        write(ROOT/"lock.json",encode(dict(time=stamp(), files=inputs())))
        write(ROOT/"seed.json",encode(dict(time=stamp(), seed=secrets.randbits(96))))
    lock = load(ROOT/"lock.json")
    draw = load(ROOT/"seed.json")
    check(lock["files"] == inputs() and lock["time"] < draw["time"],"lock")
    plans_data = {role:describe(pair) for role,pair in plans().items()}
    rows = list(sample(draw["seed"]))
    report = dict(designs=plans_data, controls={
        kind:summary([r for r in rows if r["kind"]==kind]) for kind in ("uniform","prefix")})
    out = io.StringIO()
    writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    for name,buf in (("summary.json",encode(report)), ("controls.csv",out.getvalue().encode())):
        path = ROOT/name
        if create:
            write(path,buf)
        check(buf == path.read_bytes(), name)
    for role,row in plans_data.items():
        print(role, row["prefixes"]["16"])
    for kind,res in report["controls"].items():
        print(kind,res)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect",action="store_true")
    run(parser.parse_args().collect)
