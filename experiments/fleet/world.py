"""Hidden settings and unfiltered sampling for T14."""
import random
from itertools import product

UNITS = "ABCDEFGH"
KINDS = ("standard","standard","inset","exchange","pair","item","even","repeat")
DIGITS = "01234"
N = 2048


def read(tape,kind):
    p = list(DIGITS)
    last = 0
    out = ""
    for index,x in enumerate(tape,1):
        i = p.index(x)
        out += str(i)
        if i>=3 and kind=="exchange":
            p[0],p[i] = p[i],p[0]
        else:
            offset = i>=3 and (kind=="inset" or kind=="pair" and last>=3
                               or kind=="item" and x=="2" or kind=="even" and index%2==0)
            stay = kind=="repeat" and last==i==4
            p.insert(i if stay else int(offset),p.pop(i))
        last = i
    return out


def factory(seed):
    rng = random.Random(seed)
    settings = list(KINDS)
    rng.shuffle(settings)
    types = dict(zip(UNITS,settings))
    rows = []
    for u in UNITS:
        for _ in range(10):
            t = "".join(rng.choices(DIGITS,k=7))
            rows.append((u,t,read(t,types[u])))
    return types,rows


def short():
    return map("".join,product(DIGITS,repeat=7))


def long(seed):
    rng = random.Random(seed)
    return ["".join(rng.choices(DIGITS,k=32)) for _ in range(N)]


def label(kind):
    return "keep" if kind=="standard" else "refit" if kind in ("inset","exchange") else "extend"
