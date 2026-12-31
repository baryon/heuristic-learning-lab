"""Finite population of cabinets. Rows encode new positions as old indices."""
from itertools import permutations, product

START = "01234"
SMALL = ("01234", "10234", "20134")
PERMS = tuple("".join(p) for p in permutations(START))
PAIRS = tuple(a+b for a,b in product(PERMS, repeat=2))
F, L = "3012440123", "0312401423"


def put(order, position, code):
    i = int(position)
    perm = SMALL[i] if i < 3 else code[5*(i-3):5*(i-2)]
    return "".join(order[int(j)] for j in perm)


def readings(tape, code):
    order = START
    for t,x in enumerate(tape):
        if t == 8:
            order = START
        k = order.index(x)
        yield str(k)
        order = put(order,k,code)
