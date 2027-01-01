"""从起点向前搜索。相同列进度、末珠和接法只留最高分前缀。"""
_COLORS = [bytes.fromhex(s) for s in ('ff6961', 'ffd166', '40d6a0', '64adff')]
_PREV = [bytes.fromhex(s) for s in ('596882', '53e4e4', 'ff9f48')]
_WHITE = bytes.fromhex('f1f5ff')
_NAMES = ('未匹配', '同色', '同纹')
_expected = None
_suffix = ()


def _read(rgb):
    def pixel(x, y):
        i = 3 * (21 * y + x)
        return rgb[i:i+3]

    def bead(x, y):
        c = pixel(x, y)
        if c not in _COLORS:
            return None
        if pixel(x-1, y+1) == c:
            shape = 0 if pixel(x, y+1) == c else 2
        else:
            shape = 1 if pixel(x+1, y) == c else 3
        return 4 * _COLORS.index(c) + shape

    cols = []
    for x in (2, 7, 12, 17):
        col = []
        for y in (7, 12, 17, 22):
            b = bead(x, y)
            if b is None:
                break
            col.append(b)
        cols.append(tuple(col))
    left = 16 - sum(pixel(x, 26) == _WHITE for x in range(2, 18))
    return tuple(cols), bead(2, 2), _PREV.index(pixel(17, 2)), left


def _link(a, b):
    if a == b:
        return 0
    if a // 4 == b // 4:
        return 1
    if a % 4 == b % 4:
        return 2
    return 0


def _transition(key, b):
    kind = _link(key // 3, b)
    points = (4 if key % 3 == kind else 6) if kind else 0
    return b * 3 + kind, points


_TABLE = tuple(tuple(_transition(k, b) for b in range(16)) for k in range(48))


def _solve(cols, last, prev, left):
    # 各列进度从零到该列长度，序号加一个对应位的权重即取一次珠。
    size = 1
    strides = []
    for col in cols:
        strides.append(size)
        size *= len(col) + 1
    layers = [{} for _ in range(size)]
    layers[0][3 * last + prev] = (0, 0)
    n = min(left, sum(map(len, cols)))
    best = (-1, 0)
    for i, states in enumerate(layers):
        if not states:
            continue
        taken = [i // w % (len(col) + 1) for w, col in zip(strides, cols)]
        if sum(taken) == n:
            best = max(best, max(states.values()))
            continue
        for a, p in enumerate(taken):
            if p == len(cols[a]):
                continue
            bead = cols[a][p]
            dest = layers[i + strides[a]]
            for key, (value, path) in states.items():
                new, gain = _TABLE[key][bead]
                candidate = (value + gain, 4 * path + a)
                if candidate > dest.get(new, (-1, 0)):
                    dest[new] = candidate
    return tuple((best[1] >> (2 * k)) & 3 for k in reversed(range(n)))


def decide(rgb):
    global _expected, _suffix
    state = _read(rgb)
    cols, last, prev, left = state
    if state != _expected or not _suffix:
        _suffix = _solve(*state)
    if not _suffix:
        return 0, '无可取珠。'
    a, _suffix = _suffix[0], _suffix[1:]
    b = cols[a][0]
    key, points = _TABLE[3 * last + prev][b]
    new_cols = cols[:a] + (cols[a][1:],) + cols[a+1:]
    _expected = new_cols, b, key % 3, left - 1
    return a, '全程最高分路径，本步' + _NAMES[key % 3] + '得' + str(points) + '原始分。'
