"""按单馆最短覆盖距离剪枝，逐个检验双馆总漏签上限。"""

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
    walls, robot, marks = board
    floor = [p for p in range(25) if not (walls >> p & 1)]
    index = {p: i for i, p in enumerate(floor)}
    size = len(floor)
    points = [p for p in floor if marks >> p & 1]
    bits = {p: 1 << i for i, p in enumerate(points)}
    moves = []
    for p in floor:
        x = p % 5
        dest = (p - 5, p + 1 if x < 4 else p, p + 5, p - 1 if x else p)
        moves.append([(index.get(q, index[p]), ~bits.get(q, 0)) for q in dest])

    # 单馆状态编号为 余点掩码 * 可行格数 + 车所在格编号。
    trans, counts, expanded = [], [], []
    for mask in range(1 << len(points)):
        counts.extend([mask.bit_count()] * size)
        expanded.append(sum(1 << p for p in points if mask & bits[p]))
        for directions in moves:
            trans.append(tuple((mask & keep) * size + q for q, keep in directions))

    # need[t][s] 是从 s 出发，独走 t 步后最少剩几处。
    # 首次降到 k 的 t 是覆盖到只余 k 处的最短距离。
    need = [counts]
    for t in range(steps):
        prev = need[-1]
        need.append([min(prev[a], prev[b], prev[c], prev[d]) for a, b, c, d in trans])
    order = list(map(sum, zip(*need)))

    def visible(s):
        mask, p = divmod(s, size)
        return walls, floor[p], expanded[mask]

    start = (len(expanded) - 1) * size + index[robot]
    return start, trans, need, order, visible


def _solve(steps, left, right):
    a, lt, ln, lo, lv = _hall(left, steps)
    b, rt, rn, ro, rv = _hall(right, steps)
    best = ln[0][a] + rn[0][b]
    path = ()
    quota = min(1, best - 1)
    visits = 0
    capped = False

    while 0 <= quota < best:
        seen = {}
        stack = []
        if ln[steps][a] + rn[steps][b] <= quota:
            stack.append((a, b, steps, ()))
        while stack:
            x, y, t, prefix = stack.pop()
            key = (x << 11) | y
            # 相同位置和余点，先到者可执行晚到者的全部续步。
            if seen.get(key, -1) >= t:
                continue
            seen[key] = t
            missing = ln[0][x] + rn[0][y]
            if missing < best:
                best, path = missing, prefix
            if missing <= quota:
                break
            visits += 1
            if visits >= _LIMIT:
                capped = True
                break
            t -= 1
            lbound, rbound = ln[t], rn[t]
            choices = []
            for d in range(4):
                u, v = lt[x][d], rt[y][d]
                if lbound[u] + rbound[v] > quota:
                    continue
                if seen.get((u << 11) | v, -1) >= t:
                    continue
                choices.append((lo[u] + ro[v], d, u, v))
            choices.sort(reverse=True)
            for _, d, u, v in choices:
                stack.append((u, v, t, prefix + (d,)))

        if capped or quota == 0:
            break
        # 先找十一点，再争满分。十一点不可达才逐级放宽。
        if best <= quota:
            if quota > 1:
                break
            quota = 0
        else:
            quota += 1

    reason = ("触及预算，保留" if capped else "搜索完成，最优") + str(12 - best) + "点"
    _PLAN.clear()
    for t, d in zip(range(steps, 0, -1), path + (0,) * (steps - len(path))):
        _PLAN[t, lv(a), rv(b)] = d, reason
        a, b = lt[a][d], rt[b][d]


def decide(rgb):
    steps = sum(rgb[i] == 124 for i in _BARS)
    left, right = _read(rgb, 0), _read(rgb, 18)
    key = steps, left, right
    if key not in _PLAN:
        _solve(steps, left, right)
    return _PLAN[key]
