"""取每步少得的分数除以二作为非负边长，搜索最小损失。"""
_BACKGROUND = b'\x10\x18\x27'
_WHITE = b'\xf1\xf5\xff'
_PREVIOUS = {b'\x59\x68\x82': 0, b'\x53\xe4\xe4': 1, b'\xff\x9f\x48': 2}
_NAMES = ('无匹配', '同色', '同纹')


def _pixel(rgb, x, y):
    i = 3 * (21 * y + x)
    return rgb[i:i + 3]


def _bead(rgb, x, y):
    color = _pixel(rgb, x, y)
    if color == _BACKGROUND:
        return None
    # 左上、正上、正左三点对方、十、叉、丁依次为 111、011、100、110。
    pattern = (_pixel(rgb, x - 1, y - 1) == color,
               _pixel(rgb, x, y - 1) == color,
               _pixel(rgb, x - 1, y) == color)
    return color, pattern


def _decode(rgb):
    columns = []
    for c in range(4):
        column = []
        for r in range(4):
            bead = _bead(rgb, 2 + 5 * c, 7 + 5 * r)
            if bead is None:
                break
            column.append(bead)
        columns.append(column)
    previous = _PREVIOUS[_pixel(rgb, 17, 2)]
    used = sum(_pixel(rgb, x, 26) == _WHITE for x in range(2, 18))
    return columns, _bead(rgb, 2, 2), previous, 16 - used


_POINTS = {_WHITE: 6, bytes.fromhex('68829d'): 2, bytes.fromhex('abc0db'): 4}
_WEIGHTS = (1, 5, 25, 125)


def _link(a, b):
    if a == b:
        return 0
    if a[0] == b[0]:
        return 1
    return 2 if a[1] == b[1] else 0


def _least_loss(cols, last, prev, left):
    # 进度各占一位五进制数。仅在首次弹出时确定最短距离。
    count = min(left, sum(map(len, cols)))
    levels = [[] for _ in range(3 * count + 1)]
    levels[0].append((0, last, prev, count, -1))
    settled = set()
    for loss, queue in enumerate(levels):
        while queue:
            pos, tail, old, remaining, first = queue.pop()
            if remaining == 0:
                return first, 6 * count - 2 * loss
            key = pos, tail, old
            if key in settled:
                continue
            settled.add(key)
            for a, stride in enumerate(_WEIGHTS):
                i = pos // stride % 5
                if i == len(cols[a]):
                    continue
                bead = cols[a][i]
                method = _link(tail, bead)
                extra = int(method == old) if method else 3
                levels[loss + extra].append((pos + stride, bead, method, remaining - 1,
                                             a if first == -1 else first))


def decide(rgb):
    cols, tail, prev, left = _decode(rgb)
    a, value = _least_loss(cols, tail, prev, left)
    if a < 0:
        return 0, '无可取珠。'
    link = _link(tail, cols[a][0])
    gain = (4 if link == prev else 6) if link else 0
    current = sum(_POINTS.get(_pixel(rgb, x, 28), 0) for x in range(2,18))
    final = (current + value) * 100 // 96
    return a, _NAMES[link] + '得' + str(gain) + '原始分，预计终局' + str(final) + '分。'
