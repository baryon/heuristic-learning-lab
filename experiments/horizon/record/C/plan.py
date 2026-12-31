"""Adaptive budget allocation for capped frequency ordering."""

from collections import Counter

# Six represents all caps >= 6, including no cap, through length twelve.
_CAPS = (1, 2, 3, 4, 5, 6)
_TOOLS = '01234'


def _fits(cap, tape, slots):
    counts = [0] * 5
    box = list(range(5))
    for x, y in zip(tape, slots):
        tool = int(x)
        if box[int(y)] != tool:
            return False
        counts[tool] = min(cap, counts[tool] + 1)
        # Stable sort after promotion makes the new use win any tie.
        box.remove(tool)
        box.insert(0, tool)
        box.sort(key=counts.__getitem__, reverse=True)
    return True


def _witness(k):
    # At read 2*j+2 (1 <= j <= k) the output is 1 iff the cap is <= j.
    return '00' + '10' * k


def _code(cap):
    return 0 if cap == 6 else cap


def _transitions(state):
    """One branch for each possible next tool in recency order."""
    positions = []
    for cap in _CAPS:
        order = sorted(range(5), key=lambda i: min(cap, state[i]), reverse=True)
        positions.append(tuple(order.index(i) for i in range(5)))
    for i, readings in enumerate(zip(*positions)):
        masks = [0] * 5
        for j, pos in enumerate(readings):
            masks[pos] |= 1 << j
        after = (state[i] + 1,) + state[:i] + state[i+1:]
        yield after, tuple(m for m in masks if m.bit_count() >= 2)


def _agreement():
    """Immutable counts of orders on which a pair agrees at every read.

    Each DP entry counts prefixes with the given recency-ordered raw counts,
    and a group of caps which still have identical reading histories.
    Every new reading partitions the group. Singleton groups cannot contribute
    to any off-diagonal entry. No hidden device data enters this calculation.
    """
    result = [()]
    live = {((0,) * 5, 63): 1}
    for length in range(1, 13):
        following = Counter()
        cache = {}
        for (state, group), mass in live.items():
            if state not in cache:
                cache[state] = tuple(_transitions(state))
            for after, masks in cache[state]:
                for mask in masks:
                    part = group & mask
                    if part.bit_count() >= 2:
                        following[after, part] += mass
        live = following
        totals = Counter()
        for (_, group), mass in live.items():
            totals[group] += mass

        def overlap(a, b):
            if a == b:
                return 5 ** length
            mask = (1 << (a-1)) | (1 << (b-1))
            return sum(mass for group, mass in totals.items()
                       if group & mask == mask)

        result.append(tuple(tuple(overlap(a, b) for b in _CAPS) for a in _CAPS))
    return tuple(result)


_AGREE = _agreement()


def plan(rows, horizon, remaining, limit):
    # Group survivors by predictive equivalence, preserving holes in the set.
    ceiling = max(1, horizon // 2)
    reps = {}
    for cap in _CAPS:
        if all(_fits(cap, t, s) for t, s in rows):
            reps[min(cap, ceiling)] = cap
    choices = tuple(reps.values())
    if len(choices) == 1:
        return _code(choices[0]), None, True, ''

    # Uniform prior over distinct feasible predictive behaviours. The full
    # horizon dominates shorter orders in difficulty, by prefix consistency.
    def score(cap):
        matches = _AGREE[horizon][cap-1]
        return sum(matches[c-1] for c in choices), cap

    chosen = max(choices, key=score)
    rival = next(c for c in choices if c != chosen)
    challenge = _code(rival), _witness(min(chosen, rival))

    # Only the smaller member of any pair sets its distinguishing length.
    # Every feasible split is visible in a single prefix of the same tape.
    short_ok = choices[-2] <= 3
    available = min(remaining, limit)
    k = max((c for c in choices[:-1] if 2*c + 2 <= available), default=0)
    test = _witness(k) if k else ''
    return _code(chosen), challenge, short_ok, test
