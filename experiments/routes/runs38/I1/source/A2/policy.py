"""按剩余盘面逆推最优分和唯一必用接法。"""

from itertools import product

_COLORS = {b'\xffia': 0, b'\xff\xd1f': 4, b'@\xd6\xa0': 8, b'd\xad\xff': 12}
_LINKS = {b'Yh\x82': 0, b'S\xe4\xe4': 1, b'\xff\x9fH': 2}
_PATTERNS = {(1, 1, 1): 0, (0, 1, 1): 1, (1, 0, 0): 2, (1, 1, 0): 3}


def _read(rgb):
    def bead(i):
        c = rgb[i:i+3]
        if c == b'\x10\x18\x27':
            return None
        # 仅检查左上、上、左三个位置即可区分四种纹样。
        key = (rgb[i-66:i-63] == c, rgb[i-63:i-60] == c, rgb[i-3:i] == c)
        return _COLORS[c] + _PATTERNS[key]

    columns = []
    for x in (2, 7, 12, 17):
        items = []
        for y in (7, 12, 17, 22):
            b = bead((y * 21 + x) * 3)
            if b is None:
                break
            items.append(b)
        columns.append(tuple(items))
    return tuple(columns), bead(132), _LINKS[rgb[177:180]]


def _link(a, b):
    if a == b:
        return 0
    if a // 4 == b // 4:
        return 1
    if a % 4 == b % 4:
        return 2
    return 0


_MATCH = tuple(tuple(_link(a, b) for b in range(16)) for a in range(16))


_STRIDE = (1, 5, 25, 125)


def _options(board, counts, pos, values):
    for j, k in enumerate(counts):
        if k < len(board[j]):
            yield j, board[j][k], values[pos + _STRIDE[j]][j]


def _plan(board, tail, previous):
    # 每个值是 (上次接法为无的最优分, 所有最优动作共同的非零接法或0)。
    # 各候选原始分都是偶数，重复接法最多使其减少2分。
    # 故只有全部最优动作都重复接法时，最优值才下降，且恰降2分。
    values = [None] * 625
    size = tuple(map(len, board))
    for counts in product(*(range(n, -1, -1) for n in size)):
        a, b, c, d = counts
        pos = a + 5*b + 25*c + 125*d
        if not pos:
            break
        options = list(_options(board, counts, pos, values))
        row = [None] * 4
        for j, n in enumerate(counts):
            if not n:
                continue
            matches = _MATCH[board[j][n-1]]
            best = forced = 0
            for _, item, (future, common) in options:
                link = matches[item]
                value = future + ((4 if common == link else 6) if link else 0)
                if value > best:
                    best, forced = value, link
                elif value == best and forced != link:
                    forced = 0
            row[j] = best, forced
        values[pos] = row

    # 只沿实际选中的路径恢复动作。最优分相同则取最左列。
    counts = [0] * 4
    pos = total = 0
    actions = []
    for _ in range(sum(size)):
        best = -1
        for j, item, (future, common) in _options(board, counts, pos, values):
            link = _MATCH[tail][item]
            gain = (4 if previous == link else 6) if link else 0
            score = gain + future - (2 if link and link == common else 0)
            if score > best:
                best, choice, next_tail, next_link = score, j, item, link
        if not actions:
            total = best
        actions.append(choice)
        counts[choice] += 1
        pos += _STRIDE[choice]
        tail, previous = next_tail, next_link
    actions.reverse()
    return total, actions


_expected = None
_actions = []
_remaining = 0


def decide(rgb):
    global _expected, _actions, _remaining
    state = _read(rgb)
    board, tail, prev = state
    if _expected != state:
        _remaining, _actions = _plan(*state)
    if not _actions:
        return 0, '无珠可取。'
    j = _actions.pop()
    item = board[j][0]
    link = _MATCH[tail][item]
    gain = (4 if prev == link else 6) if link else 0
    _expected = board[:j] + (board[j][1:],) + board[j+1:], item, link
    _remaining -= gain
    reason = ('调整串尾', '同色异纹', '异色同纹')[link]
    return j, reason + '，本步原始分' + str(gain) + '，之后至多再得' + str(_remaining) + '分。'
