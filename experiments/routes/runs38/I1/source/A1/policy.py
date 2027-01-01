"""按已走步数逐层求出最优前缀，保留完整动作序列。"""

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


def _plan(board, tail, previous):
    # 各列已取数占三位。相同位置、串尾和接法有完全相同的后续选择。
    layer = {(0, tail, previous): (0, 0, 0)}
    size = sum(map(len, board))
    for _ in range(size):
        new = {}
        for (pos, bead, prev), (total, gains, moves) in layer.items():
            for j, col in enumerate(board):
                offset = 3 * j
                n = (pos >> offset) & 7
                if n == len(col):
                    continue
                item = col[n]
                link = _MATCH[bead][item]
                gain = (4 if prev == link else 6) if link else 0
                key = (pos + (1 << offset), item, link)
                # 总分相同时，先比较各步收益，再优先选靠左的列。
                candidate = (total + gain, (gains << 3) + gain, (moves << 2) + 3 - j)
                if candidate > new.get(key, ()):
                    new[key] = candidate
        layer = new
    total, gains, moves = max(layer.values())
    return total, [3 - ((moves >> (2 * i)) & 3) for i in range(size)]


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
