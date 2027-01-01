# Both calibrations are triangular profiles on the two diagonal coordinates.
# One process handles a single lamp.
_universe = []
_previous = {}
_remaining = []


def profiles(coordinates):
    return [tuple(max(0, h - b * abs(a - c)) for a in coordinates)
            for c in range(-3, 4) for h in range(3, 7) for b in range(1, 4)]


def compatible(seen):
    global _previous, _remaining
    if not _universe:
        sums = profiles([j // 7 + j % 7 - 6 for j in range(49)])
        diffs = profiles([j // 7 - j % 7 for j in range(49)])
        clip = tuple(range(10)) + (9, 9, 9)
        for f in sums:
            for g in diffs:
                _universe.append(tuple(clip[a + b] for a, b in zip(f, g)))
    if _remaining and all(seen.get(j) == z for j, z in _previous.items()):
        pool = _remaining
        readings = [(j, z) for j, z in seen.items() if j not in _previous]
    else:
        pool = _universe
        readings = list(seen.items())
    for j, z in readings:
        pool = [t for t in pool if t[j] == z]
    _previous, _remaining = seen, pool
    if pool:
        return pool
    # Out-of-family fallback. Keep every visible reading exactly.
    errors = [sum(abs(t[j] - z) for j, z in seen.items()) for t in _universe]
    low = min(errors)
    return [tuple(seen.get(j, t[j]) for j in range(49))
            for t, error in zip(_universe, errors) if error == low]


def prediction(pool, unknown):
    if len(pool) == 1:
        return list(pool[0]), (unknown[0] if len(unknown) > 40 else -3)
    # Equal mass for each surviving parameter combination. A full candidate
    # that agrees with the largest number of entries across the pool wins ties.
    counts = {}
    probe = -3
    best = None
    logmass = {0: 0.0}
    for j in unknown:
        col = [t[j] for t in pool]
        hist = [col.count(k) for k in range(10)]
        counts[j] = hist
        if len(unknown) == 40:
            continue
        distinct = 0
        cost = 0.0
        for n in hist:
            if n:
                distinct += 1
                if n not in logmass:
                    logmass[n] = n * math.log(n)
                cost += logmass[n]
        # Entropy maximization, followed by cardinality on the final split.
        priority = (distinct, -cost) if len(unknown) == 41 else (-cost, distinct)
        if best is None or priority > best:
            best, probe = priority, j
    chosen = max(pool, key=lambda t: sum(counts[j][t[j]] for j in unknown))
    return list(chosen), probe


def controls(pool, targets):
    commands = []
    for x, target in enumerate(targets):
        loss = [abs(z - target) for z in range(10)]
        wins = [0] * 7
        start = 7 * x
        for table in pool:
            row = [loss[z] for z in table[start:start + 7]]
            minimum = min(row)
            for y, value in enumerate(row):
                if value == minimum:
                    wins[y] += 1
        commands.append(wins.index(max(wins)))
    return commands


def decide(rgb):
    seen = {}
    unknown = []
    targets = []
    for x in range(7):
        base = 27 * x
        targets.append((rgb[base + 21] - 40) // 20)
        for y in range(7):
            red = rgb[base + 3 * y]
            j = x * 7 + y
            if red == 20:
                unknown.append(j)
            else:
                seen[j] = (red - 40) // 20
    pool = compatible(seen)
    table, probe = prediction(pool, unknown)
    commands = controls(pool, targets)
    reason = '按两斜向峰的叠加读数保留%d种解释，按行选择最常命中的刻度。' % len(pool)
    if probe != -3:
        reason += '测第%d格来区分候选。' % probe
    return [probe, table, commands], reason
