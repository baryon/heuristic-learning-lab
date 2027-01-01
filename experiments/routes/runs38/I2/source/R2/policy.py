"""串珠换纹。全盘可见，寻找累计失分最小的路径。"""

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


def _solve(columns, tail, prev):
    # 每颗珠子在本次规划中有固定位置编号，0 代表当前串尾。
    beads = [tail]
    ids = []
    for col in columns:
        start = len(beads)
        beads.extend(col)
        ids.append(tuple(range(start, len(beads))))

    links = []
    for color, shape in beads:
        row = []
        for c, s in beads:
            if (c == color) == (s == shape):
                row.append(0)
            else:
                row.append(1 if c == color else 2)
        links.append(row)
    gains = ((0, 6, 6), (0, 4, 6), (0, 6, 4))
    # 一单位损失为两分，所有边权非负。当前损失桶内还可产生零代价边。
    count = len(beads) - 1
    complete = tuple(map(len, columns))
    buckets = [[] for _ in range(3 * count + 1)]
    start = (0, 0, 0, 0)
    buckets[0].append((start, 0, prev, 0))
    fixed = set()
    for debt, queue in enumerate(buckets):
        while queue:
            pos, last, old, route = queue.pop()
            if pos == complete:
                value = 6 * count - 2 * debt
                break
            key = pos, last, old
            if key in fixed:
                continue
            fixed.add(key)
            for c, i in enumerate(pos):
                if i == complete[c]:
                    continue
                nxt = ids[c][i]
                kind = links[last][nxt]
                cost = int(old == kind) if kind else 3
                after = pos[:c] + (i + 1,) + pos[c + 1:]
                buckets[debt + cost].append((after, nxt, kind, (route << 2) | c))
        else:
            continue
        break

    pos, last = start, 0
    path = []
    for shift in range(2 * count - 2, -1, -2):
        move = (route >> shift) & 3
        nxt = ids[move][pos[move]]
        kind = links[last][nxt]
        gain = gains[prev][kind]
        reason = ('换珠', '同色', '同纹')[kind] + '，本步得' + str(gain)
        reason += '分，含本步余程最高' + str(value) + '原始分。'
        remaining = tuple(col[i:] for col, i in zip(columns, pos))
        path.append(((remaining, beads[last], prev), (move, reason)))
        pos = pos[:move] + (pos[move] + 1,) + pos[move + 1:]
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
