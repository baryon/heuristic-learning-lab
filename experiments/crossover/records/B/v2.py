"""单馆子集位集逆推可达性，再按联合指令搜索。"""

_CELLS = tuple(3 * (11 * (i // 5) + i % 5) for i in range(25))
_BARS = tuple(3 * (11 * y + x) for y in (5, 6) for x in (1, 2, 3, 4, 6, 7, 8, 9))
_LIMIT = 160000
_PLAN = {}


def _read(rgb, offset):
    walls = marks = 0
    for p, i in enumerate(_CELLS):
        color = rgb[i + offset]
        if color == 116:
            walls |= 1 << p
        elif color == 255:
            marks |= 1 << p
        elif color == 79:
            robot = p
    return walls, robot, marks


def _hall(board, steps):
    walls, _, marks = board
    floor = {p for p in range(25) if not (walls >> p & 1)}
    moves = []
    for p in range(25):
        x = p % 5
        dest = (p - 5, p + 1 if x < 4 else p, p + 5, p - 1 if x else p)
        moves.append(tuple(q if q in floor else p for q in dest))

    expanded = [0]
    keep = [-1] * 25
    for p in range(25):
        if marks >> p & 1:
            keep[p] = ~len(expanded)
            expanded += [s | (1 << p) for s in expanded]
    size = len(expanded)
    all_bits = (1 << size) - 1
    # 位集第 m 位对应余点掩码 m。low 保留掩码中缺少目标 k 的位。
    pickups = [(p, ~v, all_bits // ((1 << ~v) + 1))
               for p, v in enumerate(keep) if v != -1]
    tables = []

    def cover(quota):
        while len(tables) <= quota:
            k = len(tables)
            initial = sum(1 << s for s in range(size) if s.bit_count() <= k)
            layers = [[initial] * 25]
            for _ in range(steps):
                via = layers[-1].copy()
                for p, bit, low in pickups:
                    # 走入 p 先签一点，再查余下步数能否满足漏签额度。
                    via[p] |= (via[p] & low) << bit
                layers.append([via[a] | via[b] | via[c] | via[d] for a,b,c,d in moves])
            tables.append(layers)
        return tables

    return moves, keep, expanded, cover


def _solve(steps, left, right):
    lt, lk, le, lc = _hall(left, steps)
    rt, rk, re, rc = _hall(right, steps)
    a, b = left[1], right[1]
    m0, n0 = len(le) - 1, len(re) - 1
    best = m0.bit_count() + n0.bit_count()
    quota = min(1, best - 1)
    visits = 0
    path = ()
    capped = False

    while 0 <= quota < best:
        l, r = lc(quota), rc(quota)
        # 若不存在满足两馆独行下界的额度分配，共用方向也不可能。
        pairs = [[(l[i][t], r[quota-i][t]) for i in range(quota + 1)]
                 for t in range(steps + 1)]
        seen = {}
        stack = [(a, b, m0, n0, steps, ())]
        while stack:
            x, y, m, n, t, prefix = stack.pop()
            key = (x << 17) | (y << 12) | (m << 6) | n
            if seen.get(key, -1) >= t:
                continue
            seen[key] = t
            missing = m.bit_count() + n.bit_count()
            if missing < best:
                best, path = missing, prefix
            if missing <= quota:
                break
            visits += 1
            if visits >= _LIMIT:
                capped = True
                break
            t -= 1
            choices = []
            for d in range(4):
                u, v = lt[x][d], rt[y][d]
                j, k = m & lk[u], n & rk[v]
                new = (u << 17) | (v << 12) | (j << 6) | k
                if seen.get(new, -1) >= t:
                    continue
                sj, sk = 1 << j, 1 << k
                for L, R in pairs[t]:
                    if L[u] & sj and R[v] & sk:
                        choices.append((j.bit_count() + k.bit_count(), d, u, v, j, k))
                        break
            choices.sort(reverse=True)
            for _, d, u, v, j, k in choices:
                stack.append((u, v, j, k, t, prefix + (d,)))

        if capped or quota == 0:
            break
        if best <= quota:
            if quota > 1:
                break
            quota = 0
        else:
            quota += 1

    reason = ("触及预算，保留" if capped else "子集搜索完成，最优") + str(12 - best) + "点"
    _PLAN.clear()
    for t, d in zip(range(steps, 0, -1), path + (0,) * (steps - len(path))):
        _PLAN[t, (left[0], a, le[m0]), (right[0], b, re[n0])] = d, reason
        a, b = lt[a][d], rt[b][d]
        m0, n0 = m0 & lk[a], n0 & rk[b]


def decide(rgb):
    steps = sum(rgb[i] == 124 for i in _BARS)
    left, right = _read(rgb, 0), _read(rgb, 18)
    key = steps, left, right
    if key not in _PLAN:
        _solve(steps, left, right)
    return _PLAN[key]
