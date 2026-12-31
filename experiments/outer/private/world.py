"""Private generator. No solver imports this module."""
import random
from itertools import product

KINDS = ("same", "surface", "drift", "novel")
GRID = list(product(range(4), repeat=4))
LENGTH = 96


def truth(x, kind="same"):
    a, b, c, d = x
    target = a + c + 2 * (b >= 2)
    if kind == "drift":
        target += 2 * (a >= 2 and c % 2 == 1)
    elif kind == "novel":
        target += 2 * (b % 2 == 1 and c >= 2)
    return target % 4


def history(seed):
    rng = random.Random(seed)
    rows = [(a, 2*k + rng.randrange(2), c, c)
            for a,c,k in product(range(4),range(4),range(2))]
    rng.shuffle(rows)
    return [(*x, (truth(x) + error(rng)) % 4) for x in rows]


def error(rng):
    return rng.randint(1,3) if rng.randrange(32) == 0 else 0


def cohort(seed, n, pilot=False):
    # The four counterfactuals of a block share inputs, errors and switch time.
    # Pilot stations are instead independent, so one cannot diff twin logs.
    rng = random.Random(seed)
    kinds = KINDS[:3] if pilot else KINDS
    rows = []
    for block in range(n):
        for kind in kinds:
            if pilot or kind == KINDS[0]:
                source = rng.getrandbits(96)
                first = rng.randint(25,57)
            rows.append((block, kind, source, first))
    rng.shuffle(rows)
    return {f"U{i:04d}": row for i,row in enumerate(rows, 1)}


def samples(kind, seed, first):
    rng = random.Random(seed)
    for t in range(1,LENGTH+1):
        a,b,c,d = (rng.randrange(4) for _ in range(4))
        now = kind if t >= first else "same"
        x = (a,b,c,d if now == "surface" else c)
        clean = truth(x, now)
        yield x, (clean + error(rng)) % 4, clean
