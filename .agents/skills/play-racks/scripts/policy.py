from collections import Counter
from functools import cache


def observe(rgb):
    rows = []
    for row in range(6):
        prefix = "ffc857" if row == 0 else "50e4c4"
        colors = []
        for x in range(12):
            i = ((4*row + 1)*36 + 3*x + 1)*3
            colors.append(rgb[i:i+3].hex())
        n = colors.count(prefix)
        if colors != [prefix]*n + ["344960"]*(12-n):
            raise ValueError("invalid bar")
        rows.append(n)
    if not 2 <= rows[0] <= 10:
        raise ValueError("invalid length")
    return rows[0], [12 - n for n in rows[1:]]


def prior():
    """Count ordered cuts yielding each multiset under the public standard rules."""
    triples = Counter()
    for x in range(2, 9):
        for y in range(2, 9):
            z = 12 - x - y
            if z >= 2:
                triples[tuple(sorted((x, y, z)))] += 1
    weights = {(): 1}
    for _ in range(5):
        expanded = Counter()
        for items, count in weights.items():
            for triple, frequency in triples.items():
                expanded[tuple(sorted(items + triple, reverse=True))] += count * frequency
        weights = expanded
    return weights


@cache
def possible(items, space):
    """Existence of an offline packing is necessary, not sufficient for online success."""
    if not items:
        return True
    if items[0] > space[0] or 1 in space:
        return False
    for i, capacity in enumerate(space):
        if capacity < items[0]:
            break
        if i and capacity == space[i-1]:
            continue
        rest = list(space)
        rest[i] -= items[0]
        if possible(items[1:], tuple(sorted(rest, reverse=True))):
            return True
    return False


weights = prior()


def decide(rgb):
    global weights
    size, free = observe(rgb)
    # All compatible sequences have the same number of items left. The common
    # denominator in the probability of drawing this size cancels.
    posterior = {}
    for items, count in weights.items():
        if size in items:
            k = items.index(size)
            posterior[items[:k] + items[k+1:]] = count * items.count(size)
    weights = posterior
    total = sum(weights.values())
    choices = []
    for i, capacity in enumerate(free):
        if capacity < size:
            continue
        after = free.copy()
        after[i] -= size
        space = tuple(sorted(after, reverse=True))
        mass = sum(n for items, n in weights.items() if possible(items, space))
        choices.append((-mass, after[i] == 1, after[i], i))
    negative, gap, left, best = min(choices)
    reason = (f"可装组合权重占比 {-negative/total:.1%}" if total else "超出标准分布，按空隙选择")
    return best, f"来货 {size} 格，架 {best} 放完余 {left} 格，{reason}"
