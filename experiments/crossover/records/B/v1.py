"""按步数记录每对车位可达的所有巡签组合，反向恢复动作。"""

_LEFT = tuple(11 * y + x for y in range(5) for x in range(5))
_RIGHT = tuple(p + 6 for p in _LEFT)
_CELLS = _LEFT + _RIGHT
_BAR = tuple(11 * y + x for y in (5, 6) for x in (1, 2, 3, 4, 6, 7, 8, 9))
_PLAN = {}


def _moves(cells, walls):
    floor = set(cells).difference(walls)
    return {p: tuple(p + d if p + d in floor else p for d in (-11, 1, 11, -1))
            for p in floor}


def _solve(t, start, walls, points):
    # 整数的第 s 位表示已签集合 s 可达。第 i 个目标的编号 k = 2**i。
    # high[k] 保留 s 含 k 的所有位，平移 k 后合并即可给每个集合加上该点。
    span = 1 << len(points)
    universe = (1 << span) - 1
    high = {}
    mark = {}
    for i, p in enumerate(points):
        k = 1 << i
        mark[p] = k
        high[k] = (universe // ((1 << k) + 1)) << k

    left, right = _moves(_LEFT, walls), _moves(_RIGHT, walls)
    edges = {}
    for x, a in left.items():
        for y, b in right.items():
            edges[x, y] = [((u, v), mark.get(u, 0), mark.get(v, 0))
                           for u, v in zip(a, b)]

    layers = [{start: 1}]
    full = 1 << (span - 1)
    for _ in range(t):
        nxt = {}
        for pos, states in layers[-1].items():
            for dest, u, v in edges[pos]:
                bits = states
                if u:
                    bits = (bits | (bits << u)) & high[u]
                if v:
                    bits = (bits | (bits << v)) & high[v]
                nxt[dest] = nxt.get(dest, 0) | bits
        layers.append(nxt)
        if any(bits & full for bits in nxt.values()):
            break

    possible = 0
    for bits in layers[-1].values():
        possible |= bits
    target = span - 1
    if not possible & full:
        target = 0
        while possible:
            bit = possible & -possible
            s = bit.bit_length() - 1
            if s.bit_count() > target.bit_count():
                target = s
            possible ^= bit
    pos = next(p for p, bits in layers[-1].items() if bits & (1 << target))
    score = 12 - len(points) + target.bit_count()
    reason = "逐层核验，最多可签" + str(score) + "点"

    # 逆推时只有本步到达的两格可能刚刚签过，逐一还原其先前的两种状态。
    _PLAN.clear()
    for i in range(len(layers) - 2, -1, -1):
        candidates = 1 << target
        for cell in pos:
            k = mark.get(cell)
            if k:
                candidates |= candidates >> k
        for parent, bits in layers[i].items():
            overlap = bits & candidates
            if not overlap:
                continue
            for d, (dest, _, _) in enumerate(edges[parent]):
                if dest == pos:
                    break
            else:
                continue
            pos = parent
            target = (overlap & -overlap).bit_length() - 1
            remaining = tuple(p for p in points if not (mark[p] & target))
            _PLAN[t - i, pos, walls, remaining] = d, reason
            break


def decide(rgb):
    t = sum(rgb[p * 3] == 124 for p in _BAR)
    pos = tuple(p for p in _CELLS if rgb[p * 3] == 79)
    walls = tuple(p for p in _CELLS if rgb[p * 3] == 116)
    points = tuple(p for p in _CELLS if rgb[p * 3] == 255)
    key = t, pos, walls, points
    if key not in _PLAN:
        _solve(*key)
    return _PLAN[key]
