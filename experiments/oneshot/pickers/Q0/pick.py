import math


def _price(weight, cuts, limit):
    """Combine valid upper bounds at minimum cost. No service plan is extracted."""
    # A cut consists of a price b and a dictionary of coefficients a.
    # A nonnegative combination covering the point weights gives a score cap.
    # Dual simplex works on the price problem, starting with zero multipliers.
    m = len(cuts)
    n = len(weight)
    cost = [float(b) for b, a in cuts] + [0.] * (n + 1)
    table = []
    basic = []
    for i, (tag, value) in enumerate(weight.items()):
        row = [-float(a.get(tag, 0)) for b, a in cuts] + [0.] * n + [-float(value)]
        row[m + i] = 1.
        table.append(row)
        basic.append(m + i)
    tol = 1.e-8
    for _ in range(250):
        h = min((i for i, row in enumerate(table) if row[-1] < -tol),
                key=basic.__getitem__, default=None)
        if h is None:
            # Verify the certificate directly. Each uncovered coefficient
            # can be paid for at face value because each claim is at most 1.
            cover = dict.fromkeys(weight, 0.)
            cap = 0.
            for col, row in zip(basic, table):
                if col >= m:
                    continue
                factor = max(0., row[-1])
                b, coeffs = cuts[col]
                cap += factor * b
                for tag, a in coeffs.items():
                    cover[tag] += factor * a
            cap += sum(max(0., w - cover[k]) for k, w in weight.items())
            return min(limit, math.floor(cap + .00001))
        row = table[h]
        k = min((j for j, a in enumerate(row[:-1]) if a < -tol),
                key=lambda j: (-cost[j] / row[j], j), default=None)
        if k is None:
            break
        pivot = row[k]
        row = [a / pivot for a in row]
        basic[h] = k
        table[h] = row
        for other in table + [cost]:
            if other is row or abs(other[k]) < tol:
                continue
            f = other[k]
            for j, a in enumerate(row):
                if a:
                    other[j] -= f * a
    return limit


def _cap(items, first):
    """Fractional cover on individual ticket windows and adjacent slots."""
    if not items:
        return 0
    limit = sum(s for s, d in items.values())
    # tag t denotes the supply available at that time. (i,t) is a
    # single reservation's claim, never a joint load or a queue state.
    weight = {t: 0 for t in range(first, 10)}
    cuts = []
    for t in range(first, 9):
        cuts.append((1, {t: 1, t + 1: 1}))
    if first == 9:
        cuts.append((1, {9: 1}))
    for i, (s, d) in items.items():
        tags = {}
        for t in range(max(i, first), d + 1):
            # Earlier claims in [t-1,t] that still cover t cannot have
            # travelled before t if t is used. They reserve space first.
            near = [j for j, (v, e) in items.items() if t - 1 <= j < i and e >= t]
            need = s + sum(items[j][0] for j in near)
            if need > 5:
                continue
            old = t - 2
            forced = old < i and old in items and items[old][1] >= t and need + items[old][0] > 5
            if forced and (old, old) not in weight:
                continue
            tag = (i, t)
            weight[tag] = s
            tags[tag] = 1
            cuts.append((0, {tag: 1, t: -1}))
            for j in near:
                if (j, t) in weight:
                    cuts.append((0, {tag: 1, (j, t): -1}))
            if forced:
                # With three overlapping windows an older blocking claim
                # has to be satisfied at its release, or this one cannot fit.
                cuts.append((0, {tag: 1, (old, old): -1}))
                if (old, t) in weight:
                    cuts.append((0, {tag: 1, (old, t): 1, t: -1}))
        if tags:
            cuts.append((1, tags))
        if (i, i) in tags and (i, i + 2) in tags:
            cuts.append((1, {(i, i): 1, i + 1: 1, (i, i + 2): 1}))
    return _price(weight, cuts, limit)


def _queue(rgb):
    return [i for i in range(10) if rgb[3 * i + 2] == 100]


def _board(rgb, action):
    # Only a single supplied frame and one immediate action.
    if not action or not rgb[31]:
        return []
    boarded = []
    space = 5
    for i in _queue(rgb):
        space -= rgb[3 * i] // 80
        if space < 0:
            break
        boarded.append(i)
    return boarded


def _finish(steps):
    rgb, action, _ = steps[-1]
    return {i for i in range(10) if rgb[3 * i + 2] == 180} | set(_board(rgb, action))


def _points(groups, indices):
    return sum(groups[i][0] for i in indices)


def _match(control, p, t, action, live, bank):
    # Exact match at the boundary of the one permitted action.
    if not control or t >= 9 or control["p"][t+1:] != p[t+1:]:
        return None
    rgb = control["steps"][t+1][0]
    if bool(rgb[31]) == bool(action):
        return None
    if [i for i in _queue(rgb) if i <= t] != live:
        return None
    if any(control["p"][i] != p[i] for i in live):
        return None
    return bank + sum((control["p"][i] + 2) // 3 for i in _finish(control["steps"])) - rgb[32] // 8


def _risk(items, first, missed, departures):
    """Independent ticket exposures, weighted by local density and observed gaps."""
    def demand(left, right, active):
        return sum(s for j, (s, d) in items.items() if left <= j <= right and d >= active)

    def pair(k):
        return demand(k - (2 if k == first else 1), k, k)

    # All windows are computed from the reservation table, never from
    # predicted dispatches. A slack window weakens any phase preference.
    def persistence(k):
        load = pair(k)
        due = sum(s for j, (s, d) in items.items() if d == k and
                  (j >= k-1 or k == first))
        density = load + items.get(k+1, (0, 0))[0] + .12 * load
        slack = math.exp(-4 * due) / (1 + math.exp(6 * (density - 5.88)))
        # Observed departures of the same parity are strong anchors.
        anchor = 1.
        if k in departures:
            anchor = .28 if load > 5 or departures[k] > 5 else .035
        return anchor * (.997 - .973 * slack)

    out = {}
    for i, (s, d) in items.items():
        odd = i > first and (i - first) % 2
        # Immediate deadlines on the return parity include the last booking.
        if odd and d == i:
            hazard = .998
        else:
            # Static exposure to a conflicting pair or an overlapping
            # 3-beat window. The first window includes all residual claims.
            h = max(first, i + int(odd))
            near = demand(h - (2 if h == first else 1), i, h)
            obstruction = 0.
            if near > 5:
                obstruction = .997
            elif h >= first + 2:
                older, deadline = items.get(h - 2, (0, -1))
                if deadline >= h and older + near > 5:
                    obstruction = .97 if pair(h - 2) > 5 else .023
            hazard = .002 + .995 * obstruction * (1. if d < h + 2 else .035)
        influence = math.prod(persistence(k) for k in range(first, i, 2))
        out[i] = influence * hazard + (1. - influence) * (i in missed)
    return out


def _chance(items, risks, room):
    # Coefficients of the independent loss-count distribution, truncated
    # at the remaining budget. This distribution has no action variables.
    mass = [1.] + [0.] * room
    for i, q in risks.items():
        s = items[i][0]
        mass = [(1. - q) * v + (q * mass[j-s] if j >= s else 0.)
                for j, v in enumerate(mass)]
    return sum(mass)


def pick(case):
    failed = case["failed"]
    steps, p, control = failed["steps"], failed["p"], case["control"]
    groups = {i: ((v + 2) // 3, min(9, i + (v - 1) % 3))
              for i, v in enumerate(p) if v}
    total = _points(groups, groups)
    target = total - total // 5
    ceiling = _cap(groups, 0)
    possible = ceiling >= target
    missed = set(groups) - _finish(steps)
    departures = {t: _points(groups, _queue(rgb))
                  for t, (rgb, a, _) in enumerate(steps)
                  if a and rgb[31] and _queue(rgb)}
    best = None
    result = None
    for t, (rgb, a, _) in enumerate(steps):
        queue = _queue(rgb)
        if not queue or not rgb[31]:
            continue
        u = 1 - a
        boarded = _board(rgb, u)
        gain = _points(groups, boarded)
        bank = rgb[32] // 8 + gain
        live = [i for i in queue if i not in boarded and groups[i][1] > t]
        expire = _points(groups, queue) - gain - _points(groups, live)
        first = t + 1 + u
        items = {i: g for i, g in groups.items() if (i > t or i in live) and g[1] >= first}
        upper = min(ceiling, bank + _cap(items, first))
        room = bank + _points(items, items) - target
        risks = _risk(items, first, missed, departures)
        expected = bank + sum(items[i][0] * (1. - q) for i, q in risks.items())
        twin = _match(control, p, t, u, live, bank)
        hint = 0.
        if control and control["steps"][t][1] == u and all(
                control["steps"][j][1] == steps[j][1] for j in range(t)):
            hint = .025
        if upper < target:
            chance = 0.
        elif twin is not None:
            chance = float(twin >= target)
        elif first >= 9 or bank >= target:
            chance = 1.
        else:
            cdf = _chance(items, risks, room)
            uncertainty = .026 + .009 * (9 - first)
            chance = (1 - uncertainty) * cdf + .24 * uncertainty
            chance += .014 * min(2, upper - target) + hint
            chance = min(.989, chance)
        key = (chance, upper, expected, t)
        if best is not None and key <= best:
            continue
        best = key
        change = f"第{t+1}拍提前送走{gain}人" if u else f"第{t+1}拍改等，当拍过期{expire}人"
        focus = max((i for i in items if i in missed),
                    key=lambda i: (items[i][0] * (1 - risks[i]), -i), default=None)
        if twin is not None:
            test = f"余下需求和笼况与成功邻例吻合，预计得{twin}分"
        elif bank >= target:
            test = f"本拍后已有{bank}分"
        elif focus is not None:
            effect = "有望接回" if risks[focus] < .5 else "仍有错过风险"
            test = f"返程时点改变，原先漏掉的第{focus+1}拍到站的{items[focus][0]}人{effect}"
        else:
            test = "此前失分或返程限制了补救空间"
        if not possible:
            test = f"容量、时限和返程约束使全局至多得{ceiling}分"
        verdict = "预计达标" if chance >= .5 else "预计未达标"
        why = f"{change}。{test}。本次上界{upper}分，门槛{target}分，{verdict}。"
        result = dict(t=t, u=u, prob=round(chance, 5), solvable=possible, why=why)
    if result is None:
        return dict(t=0, u=1-steps[0][1], prob=0., solvable=possible,
                    why="没有在站且有乘客的机会，改首拍预计仍未达标。")
    return result
