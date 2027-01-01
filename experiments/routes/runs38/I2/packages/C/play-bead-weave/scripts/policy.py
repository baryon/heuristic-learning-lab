"""按四列的取珠进度求可达最高原始分。"""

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


def _best(columns, pos, tail, previous, left, memo):
    if left == 0:
        return 0, 0, 0, 0
    # 每次递归恰取一珠，同一帧内 pos 唯一确定剩余步数。
    key = pos, tail, previous
    if key in memo:
        return memo[key]
    best = -1, 0, 0, 0
    for c, p in enumerate(pos):
        if p == len(columns[c]):
            # 空列只耗步。删去空步后，末尾补取一珠不会损失分数。
            continue
        bead = columns[c][p]
        color = bead[0] == tail[0]
        shape = bead[1] == tail[1]
        if color == shape:
            link = gain = 0
        else:
            link = 1 if color else 2
            gain = 4 if previous == link else 6
        after = pos[:c] + (p + 1,) + pos[c + 1:]
        score = gain + _best(columns, after, bead, link, left - 1, memo)[0]
        if score > best[0]:
            best = score, c, gain, link
    if best[0] < 0:
        best = 0, 0, 0, 0
    memo[key] = best
    return best


def decide(rgb):
    columns, tail, previous, left = _decode(rgb)
    score, action, gain, link = _best(columns, (0, 0, 0, 0), tail, previous, left, {})
    reason = _NAMES[link] + '得' + str(gain) + '分，含本步最多再得' + str(score) + '原始分。'
    return action, reason
