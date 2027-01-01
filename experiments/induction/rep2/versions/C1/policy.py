def _bands(sign):
    coords = [j // 7 + sign * (j % 7) for j in range(49)]
    center = 3 + sign * 3
    return [[max(0, height - slope * abs(c - pos)) for c in coords]
            for pos in range(center - 3, center + 4)
            for height in range(3, 7) for slope in range(1, 4)]


_plus = _bands(1)
_minus = _bands(-1)


def _candidates(seen):
    # 亮带可以相加，单独一条的亮度不可能超过实测值。
    def fits(line):
        return all(line[j] <= z for j, z in seen)
    a = [line for line in _plus if fits(line)]
    b = [line for line in _minus if fits(line)]
    pairs = [(u, v) for u in a for v in b]
    for j, z in seen:
        if z < 9:
            pairs = [(u, v) for u, v in pairs if u[j] + v[j] == z]
        else:
            pairs = [(u, v) for u, v in pairs if u[j] + v[j] >= 9]
    if not pairs:
        best = -1
        for u in _plus:
            for v in _minus:
                score = sum(min(9, u[j] + v[j]) == z for j, z in seen)
                if score > best:
                    best, pairs = score, []
                if score == best:
                    pairs.append((u, v))
    candidates = {}
    for u, v in pairs:
        t = [min(9, p + q) for p, q in zip(u, v)]
        for j, z in seen:
            t[j] = z
        t = tuple(t)
        candidates[t] = candidates.get(t, 0) + 1
    return candidates


def _choose(tables):
    if len(tables) == 1:
        for t in tables:
            return list(t)
    counts = [[0] * 10 for j in range(49)]
    for t, w in tables.items():
        for c, value in zip(counts, t):
            c[value] += w
    def value(t):
        return tables[t], sum(c[v] for c, v in zip(counts, t))
    return list(max(tables, key=value))


def _control(tables, targets):
    # 每列用位集合表示它在本行能命中的候选表。
    weights = list(tables.values())
    n = len(weights)
    bits = [1 << k for k in range(n)]
    by_row = []
    parent = []
    choices = []
    cost = n
    for x, target in enumerate(targets):
        votes = [0] * 7
        masks = [0] * 7
        offset = 7 * x
        for k, t in enumerate(tables):
            delta = [abs(z - target) for z in t[offset:offset+7]]
            best = min(delta)
            for y, d in enumerate(delta):
                if d == best:
                    votes[y] += weights[k]
                    masks[y] |= bits[k]
        parent.append(votes.index(max(votes)))
        by_row.append(masks)
        ys = [y for y, a in enumerate(masks)
              if a not in masks[:y] and all(a == b or a & b != a for b in masks)]
        choices.append(ys)
        cost *= len(ys)

    # 控制联合搜索的最坏用时，按叶节点数乘以候选数设限。
    if cost == n or cost > 80000:
        return parent

    def evaluate(controls):
        hits = [0] * n
        for x, y in enumerate(controls):
            m = by_row[x][y]
            for k, bit in enumerate(bits):
                if m & bit:
                    hits[k] += 1
        wins = 0
        winners = 0
        points = 0
        for k, h in enumerate(hits):
            if h >= 6:
                winners |= bits[k]
                wins += weights[k]
            points += weights[k] * (100*h // 7)
        return winners, (wins, points)

    required, score = evaluate(parent)
    if required == (1 << n) - 1:
        return parent
    best_result = [score, parent]

    def visit(controls):
        x = len(controls)
        if x < 7:
            for y in choices[x]:
                visit(controls + [y])
        else:
            winners, quality = evaluate(controls)
            if winners & required == required and quality > best_result[0]:
                best_result[0] = quality
                best_result[1] = controls
    visit([])
    return best_result[1]


def decide(rgb):
    seen = []
    targets = []
    for x in range(7):
        for y in range(7):
            i = 27*x + 3*y
            if rgb[i+1] == 190:
                seen.append((7*x + y, (rgb[i] - 40) // 20))
        targets.append((rgb[27*x + 21] - 40) // 20)
    tables = _candidates(seen)
    prediction = _choose(tables)
    controls = _control(tables, targets)
    probe = -3 if len(seen) >= 9 else -2
    return [probe, prediction, controls], '按两条斜带叠加筛得' + str(len(tables)) + '种表，优先整表与共有读数，按投票与六行胜局选择控制。'
