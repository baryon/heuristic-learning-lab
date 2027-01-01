"""公开盘面下枚举四个有序列的交织，求剩余原始分的最大值。"""

from itertools import product


_BACKGROUND = b'\x10\x18\x27'
_PREVIOUS = {b'\x59\x68\x82': 0, b'\x53\xe4\xe4': 1, b'\xff\x9f\x48': 2}
_OFFSETS = tuple(3 * (21 * dy + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1))


def _read(rgb):
    def bead(x, y):
        i = 3 * (y * 21 + x)
        color = rgb[i:i + 3]
        if color == _BACKGROUND:
            return None
        pattern = tuple(rgb[i + d:i + d + 3] == color for d in _OFFSETS)
        return color, pattern

    columns = []
    for x in (2, 7, 12, 17):
        stack = []
        for y in (7, 12, 17, 22):
            item = bead(x, y)
            if item is None:
                break
            stack.append(item)
        columns.append(tuple(stack))
    i = 3 * (2 * 21 + 17)
    return tuple(columns), bead(2, 2), _PREVIOUS[rgb[i:i + 3]]


_END = (0, None, None, None)


def _best(tail, options):
    # 三种上一接法分别选优。路径节点依次记录总收益、列、本次接法、后续节点。
    if not options:
        return (_END,) * 3
    best = [(-1,)] * 3
    for column, item, children in options:
        color = item[0] == tail[0]
        shape = item[1] == tail[1]
        link = 0 if color == shape else (1 if color else 2)
        child = children[link]
        points = child[0] + (6 if link else 0)
        for previous in range(3):
            score = points - (2 if link and previous == link else 0)
            if score > best[previous][0]:
                best[previous] = (score, column, link, child)
    return best


def _plan(columns, tail, previous):
    # counts 为各列已取的个数。逆序保证每个后继都已求解。
    # 非初始位置的串尾由最近取的列唯一确定。
    sizes = tuple(map(len, columns))
    strides = (1, 5, 25, 125)
    table = [None] * 625
    for counts in product(*(range(n, -1, -1) for n in sizes)):
        a, b, c, d = counts
        pos = a + 5 * b + 25 * c + 125 * d
        options = []
        for j, k in enumerate(counts):
            if k < sizes[j]:
                children = table[pos + strides[j]][j]
                options.append((j, columns[j][k], children))
        if pos == 0:
            return _best(tail, options)[previous]
        table[pos] = [_best(columns[j][k - 1], options) if k else None
                      for j, k in enumerate(counts)]


_expected = None
_path = None


def decide(rgb):
    global _expected, _path
    state = _read(rgb)
    columns, tail, previous = state
    if _expected != state:
        _path = _plan(columns, tail, previous)
    total, col, link, child = _path
    if col is None:
        return 0, '珠盘已空。'
    new_columns = columns[:col] + (columns[col][1:],) + columns[col + 1:]
    _expected = (new_columns, columns[col][0], link)
    _path = child
    message = ('更换串尾', '同色异纹', '异色同纹')[link]
    gain = total - child[0]
    return col, message + '，本步得' + str(gain) + '分，含本步最多再得' + str(total) + '原始分。'
