"""New T12 field conditions. Calibration itself uses the T11 model."""
import random
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
T11 = ROOT.parent/"stopping"
sys.path.append(str(T11))
from itertools import permutations

PERMS = tuple("".join(row) for row in permutations("01234"))
KINDS = ("stable","hot","single","both","return")
MODES = ("auto","trigger","hold","passive")
BANDS = ("noisy","clean")
DAYS = 20
BUDGET = 24
COUNT = 160


def read(tape, code):
    order = "01234"
    slots = ""
    for i,x in enumerate(tape):
        if i == 8:
            order = "01234"
        j = order.index(x)
        slots += str(j)
        if j < 3:
            order = x+order[:j]+order[j+1:]
        else:
            perm = code[:5] if j == 3 else code[5:]
            order = "".join(order[int(v)] for v in perm)
    return slots


def config(seed):
    rng = random.Random(seed)
    a,c = rng.sample(PERMS,2)
    b,d = rng.sample(PERMS,2)
    first = rng.randint(5,10)
    return a+b, c+d, rng.choice((a+d,c+b)), first, first+rng.randint(4,7)


def days(seed,kind,band):
    initial,other,single,first,end = config(seed)
    rng = random.Random(seed^1299)
    for day in range(1,DAYS+1):
        seq = [(rng.choice("01234"),rng.randrange(4)) for _ in range(12)]
        text = "".join("0" if kind=="hot" and day>=first and hot else x for x,hot in seq)
        code = initial
        if day>=first:
            if kind=="single":
                code = single
            if kind=="both" or (kind=="return" and day<end):
                code = other
        log, orders = text[:4], text[4:]
        truth = read(log,code)
        recorded = truth
        error = rng.randrange(12)==0
        j,offset = rng.randrange(4),rng.randint(1,4)
        if band=="noisy" and error:
            recorded = truth[:j]+str((int(truth[j])+offset)%5)+truth[j+1:]
        yield code, log, recorded, orders
