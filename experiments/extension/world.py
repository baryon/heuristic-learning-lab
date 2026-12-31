"""T13 evaluation world. Not sent to the developers."""
from itertools import product
from random import Random

DIGITS = "01234"
N = 2048


def observe(tape, repaired):
    order = list(DIGITS)
    result = ""
    previous = False
    for item in tape:
        pos = order.index(item)
        result += str(pos)
        deep = pos >= 3
        order.insert(int(repaired and previous and deep), order.pop(pos))
        previous = deep
    return result


def logs():
    rng = Random(1313)
    first = []
    while len(first)<10:
        t = "".join(rng.choices(DIGITS,k=7))
        a = observe(t,True)
        if all(min(x,y)<"3" for x,y in zip(a,a[1:])):
            first.append((t,a))
    later = []
    for _ in range(12):
        t = "".join(rng.choices(DIGITS,k=7))
        later.append((t,observe(t,True)))
    return first,later


def orders(seed):
    rng = Random(seed)
    for _ in range(N):
        yield "".join(rng.choices(DIGITS,k=32))


def tapes(n):
    return map("".join, product(DIGITS,repeat=n))
