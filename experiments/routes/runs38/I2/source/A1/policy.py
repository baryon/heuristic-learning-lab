"""逐层最大化前缀得分。"""
_plan = []


def _read(rgb):
    def bead(x, y):
        # 绿通道足以区分四种颜色和底色。左边中点、左下角可区分四种纹样。
        i = 3 * (21 * y + x) + 1
        green = rgb[i]
        if green == 24:
            return None
        color = {105: 0, 209: 1, 214: 2, 173: 3}[green]
        return color * 4 + 2 * (rgb[i-3] == green) + (rgb[i+60] == green)

    cols = []
    for x in (2, 7, 12, 17):
        col = []
        for y in (7, 12, 17, 22):
            item = bead(x, y)
            if item is None:
                break
            col.append(item)
        cols.append(tuple(col))
    prev = {83: 1, 255: 2}.get(rgb[3 * (2*21+17)], 0)
    return tuple(cols), bead(2, 2), prev


def _link(old, new):
    d = old ^ new
    if not d:
        return 0
    if d < 4:
        return 1
    if d & 3 == 0:
        return 2
    return 0


_links = tuple(tuple(_link(i, j) for j in range(16)) for i in range(16))
_gain = ((0, 6, 6), (0, 4, 6), (0, 6, 4))


def _solve(cols, tail, prev):
    n = sum(map(len, cols))
    # 列深各占三位。比较值由总分、各步半分、各步动作依次组成。
    layer = {(0, tail, prev): 0}
    for t in range(n):
        dest = {}
        shift = 2 * (n - t - 1)
        for (depth, old, how), value in layer.items():
            for c, col in enumerate(cols):
                i = (depth >> (3*c)) & 7
                if i == len(col):
                    continue
                new = col[i]
                kind = _links[old][new]
                key = (depth + (1 << (3*c)), new, kind)
                points = _gain[how][kind]
                # 16 步每步最多取 3 个半分单位，动作亦只需两位。
                score = value + (points << 64) + ((points//2) << (32+shift)) + (c << shift)
                if score > dest.get(key, -1):
                    dest[key] = score
        layer = dest

    result = max(layer.values())
    value = result >> 64
    path = []
    for i in reversed(range(n)):
        move = (result >> (2*i)) & 3
        new = cols[move][0]
        kind = _links[tail][new]
        gain = _gain[prev][kind]
        reason = ('换珠', '同色', '同纹')[kind] + '，本步得' + str(gain)
        reason += '分，含本步余程最高' + str(value) + '原始分。'
        path.append(((cols, tail, prev), (move, reason)))
        cols = cols[:move] + (cols[move][1:],) + cols[move+1:]
        tail, prev = new, kind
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
