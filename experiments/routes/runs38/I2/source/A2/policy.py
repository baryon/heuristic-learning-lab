"""串珠换纹。全盘可见，逐状态求出剩余原始分的最大值。"""

_plan = []


def _read(rgb):
    def pixel(x, y):
        i = (y * 21 + x) * 3
        return rgb[i:i + 3]

    def bead(x, y):
        color = pixel(x, y)
        if color == b'\x10\x18\x27':
            return None
        shape = tuple(pixel(x + dx, y + dy) == color
                      for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        return color, shape

    columns = []
    for x in (2, 7, 12, 17):
        col = []
        for y in (7, 12, 17, 22):
            item = bead(x, y)
            if item is None:
                break
            col.append(item)
        columns.append(tuple(col))
    prev = {b'\x53\xe4\xe4': 1, b'\xff\x9f\x48': 2}.get(pixel(17, 2), 0)
    return tuple(columns), bead(2, 2), prev


def _links(items):
    result = []
    for c1, s1 in items:
        row = []
        for c2, s2 in items:
            if c1 == c2 and s1 != s2:
                row.append(1)
            elif s1 == s2 and c1 != c2:
                row.append(2)
            else:
                row.append(0)
        result.append(row)
    return result


def _search(ids, links, prev):
    # 五进制四位数表示四列深度。损失以两分为单位。
    stride = (1, 5, 25, 125)
    goal = sum(len(col) * step for col, step in zip(ids, stride))
    n = sum(map(len, ids))
    buckets = [[] for _ in range(3*n+1)]
    buckets[0].append((0, 0, prev, 0))
    visited = set()
    options = {}
    for loss, pending in enumerate(buckets):
        while pending:
            pos, last, how, path = pending.pop()
            if pos == goal:
                return loss, path, len(visited)
            key = pos, last, how
            if key in visited:
                continue
            visited.add(key)
            if pos not in options:
                moves = []
                for m, step in enumerate(stride):
                    depth = pos // step % 5
                    if depth < len(ids[m]):
                        moves.append((pos + step, ids[m][depth], m))
                options[pos] = moves
            for after, nxt, m in options[pos]:
                kind = links[last][nxt]
                extra = 3 if kind == 0 else int(kind == how)
                buckets[loss+extra].append((after, nxt, kind, (path << 2) | m))


def _solve(columns, tail, prev):
    beads = [tail]
    ids = []
    for col in columns:
        start = len(beads)
        beads.extend(col)
        ids.append(tuple(range(start, len(beads))))
    links = _links(beads)
    loss, seq, _ = _search(ids, links, prev)
    n = len(beads)-1
    value = 6*n-2*loss
    pos = [0, 0, 0, 0]
    last = 0
    path = []
    for i in reversed(range(n)):
        move = (seq >> (i*2)) & 3
        nxt = ids[move][pos[move]]
        kind = links[last][nxt]
        gain = (4 + 2*(kind != prev)) if kind else 0
        reason = ('换珠', '同色', '同纹')[kind] + '，本步得' + str(gain)
        reason += '分，含本步余程最高' + str(value) + '原始分。'
        remaining = tuple(col[j:] for col, j in zip(columns, pos))
        path.append(((remaining, beads[last], prev), (move, reason)))
        pos[move] += 1
        last, prev = nxt, kind
        value -= gain
    return path


def decide(rgb):
    state = _read(rgb)
    if not _plan or _plan[-1][0] != state:
        _plan.clear()
        _plan.extend(reversed(_solve(*state)))
    if not _plan:
        return 0, '已取完全部珠子。'
    return _plan.pop()[1]
