"""Unobserved storage dynamics. All external randomness is drawn before execution."""
import random

KINDS = ("stable", "hot", "swap", "return", "step")
STEPS = 72
LIMIT = 3
START = "01234"


def put(order, tool, rule):
    j = order.index(tool)
    if rule == "F":
        return tool + order[:j] + order[j+1:]
    if rule not in ("S", "T"):
        raise ValueError(rule)
    k = 0 if rule == "S" else max(j-1, 0)
    row = list(order)
    row[j], row[k] = row[k], row[j]
    return "".join(row)


def tape(text, rule):
    order = START
    slots = ""
    for tool in text:
        slots += str(order.index(tool))
        order = put(order, tool, rule)
    return slots


def history():
    rng = random.Random(9601)
    for _ in range(12):
        order = START
        text = ""
        for t in range(10):
            tool = order[rng.randrange(3) if t < 9 else rng.randrange(3, 5)]
            order = put(order, tool, "F")
            text += tool
        yield dict(tape=text, slots=tape(text, "F"))


def limits(seed):
    rng = random.Random(seed)
    first = rng.randint(15, 32)
    return first, first + rng.randint(12, 23)


def flow(seed, kind):
    start, end = limits(seed)
    rng = random.Random(seed ^ 9371)
    for t in range(1, STEPS+1):
        x, hot = rng.choice(START), rng.randrange(4)
        seen = rng.randrange(6) == 0
        random_tool = rng.choice(START)
        rule = "F"
        if t >= start:
            if kind == "hot" and hot:
                x = "0"
            if kind == "swap" or (kind == "return" and t < end):
                rule = "S"
            if kind == "step":
                rule = "T"
        yield x, seen, random_tool, rule
