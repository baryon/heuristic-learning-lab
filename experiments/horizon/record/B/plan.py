"""One reset suffices to obtain every distinction affordable in this family."""
from itertools import combinations

# Every cap >= 6 behaves as cumulative counting on all allowed orders.
_CAPS = (1, 2, 3, 4, 5, 6)
_PAIRS = tuple(combinations(_CAPS, 2))


def _code(c):
    return 0 if c == 6 else c


def _fits(c, rows):
    for tape, readings in rows:
        box = "01234"
        score = [0] * 5
        for x, y in zip(tape, readings):
            k = int(y)
            if box[k] != x:
                return False
            item = int(x)
            score[item] = min(c, score[item] + 1)
            rest = box[:k] + box[k+1:]
            # Insert before equal scores, even if the counter has saturated.
            j = sum(v > score[item] for v in score)
            box = rest[:j] + x + rest[j:]
    return True


def _agreement():
    """Counts of complete orders with equal answers for each pair of caps.

    A state holds raw counts in recency order (unused items last, in the
    initial order). No item names are required to extend a path by all five
    possible next requests. A mismatch permanently removes that path from
    the corresponding pair's mass.
    """
    levels = [(1,) * len(_PAIRS)]
    paths = {(0, 0, 0, 0, 0): levels[0]}
    for _ in range(12):
        following = {}
        for counts, mass in paths.items():
            ranks = []
            for c in _CAPS:
                order = sorted(range(5), key=lambda i: -min(c, counts[i]))
                ranks.append(tuple(order.index(i) for i in range(5)))
            for j, value in enumerate(counts):
                nxt = (value + 1,) + counts[:j] + counts[j+1:]
                if nxt not in following:
                    following[nxt] = [0] * len(_PAIRS)
                target = following[nxt]
                for i, (a, b) in enumerate(_PAIRS):
                    if ranks[a-1][j] == ranks[b-1][j]:
                        target[i] += mass[i]
        paths = following
        levels.append(tuple(map(sum, zip(*paths.values()))))
    return tuple(levels)


# Immutable combinatorial constants, independent of all device observations.
_MATCH = _agreement()


def _choose(classes, horizon):
    # Give each remaining prediction class equal weight. Self-agreement is
    # identical for all candidates and can be omitted.
    scores = {c: 0 for c in classes}
    for (a, b), mass in zip(_PAIRS, _MATCH[horizon]):
        if a in scores and b in scores:
            scores[a] += mass
            scores[b] += mass
    return max(classes, key=lambda c: (scores[c], c))


def _length(c):
    return 2*c + 2


def _probe(c):
    # Just before step 2k+2 the counts are k+1 and k, with 1 more recent.
    return "00" + "10"*c


def plan(rows, horizon, remaining, limit):
    live = [c for c in _CAPS if _fits(c, rows)]
    # All caps with no observable separation from the largest survivor
    # represent one prediction class. Keep a genuinely compatible member.
    cuts = [c for c in live[:-1] if _length(c) <= horizon]
    if not cuts:
        return _code(live[-1]), None, True, ""

    classes = cuts + [live[-1]]
    primary = _choose(classes, horizon)
    rival = next(c for c in classes if c != primary)
    challenge = _code(rival), _probe(min(primary, rival))
    short_ok = _length(cuts[-1]) <= 8

    # Every affordable cut is revealed in the same string. Longer strings
    # or additional independent resets cannot refine the resulting partition.
    budget = min(remaining, limit)
    affordable = [c for c in cuts if _length(c) <= budget]
    test = _probe(affordable[-1]) if affordable else ""
    return _code(primary), challenge, short_ok, test
