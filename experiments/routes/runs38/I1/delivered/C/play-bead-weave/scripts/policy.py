"""串珠换纹。首步求出最优列序，局内按进度条取回。"""

_BG = b"\x10\x18\x27"
_LINK = {b"\x59\x68\x82": 0, b"\x53\xe4\xe4": 1, b"\xff\x9f\x48": 2}
_NAMES = ("无匹配", "同色", "同纹")
_plan = {}


def _bead(rgb, x, y):
    i = 3 * (21 * y + x)
    color = rgb[i:i + 3]
    if color == _BG:
        return None
    # 左上、正上、正左对方块、十字、交叉、丁字分别是 111、011、100、110。
    shape = tuple(rgb[i + d:i + d + 3] == color for d in (-66, -63, -3))
    return color, shape


def _read(rgb):
    stacks = []
    for x in (2, 7, 12, 17):
        stack = []
        for y in (7, 12, 17, 22):
            bead = _bead(rgb, x, y)
            if bead is None:
                break
            stack.append(bead)
        stacks.append(stack)
    i = 3 * (2 * 21 + 17)
    return stacks, _bead(rgb, 2, 2), _LINK[rgb[i:i + 3]]


def _solve(stacks, tail, previous):
    lengths = tuple(map(len, stacks))
    table = {}

    def best(pos, last, prev):
        # 固定列进度后，末珠只可能来自四列中某一列的刚取出位置。
        key = (pos, last, prev)
        if key in table:
            return table[key][0]
        optimum = -1
        for c in range(4):
            k = pos[c]
            if k == lengths[c]:
                continue
            bead = stacks[c][k]
            color = bead[0] == last[0]
            shape = bead[1] == last[1]
            link = 0 if color == shape else (1 if color else 2)
            points = 0 if not link else (4 if link == prev else 6)
            nxt = pos[:c] + (k + 1,) + pos[c + 1:]
            after = (nxt, bead, link)
            total = points + best(*after)
            if total > optimum:
                optimum = total
                move = (total, c, points, after)
        if optimum == -1:
            table[key] = (0, None, 0, None)
            return 0
        table[key] = move
        return optimum

    state = ((0, 0, 0, 0), tail, previous)
    best(*state)
    result = []
    while state[0] != lengths:
        value, column, gain, state = table[state]
        name = _NAMES[state[2]]
        result.append((column, f"{name}得{gain}分，含本步最多可得{value}原始分。"))
    table.clear()
    return result


def decide(rgb):
    global _plan
    i = 3 * (26 * 21 + 2)
    step = rgb[i:i + 48:3].count(241)
    if step == 0 or step not in _plan:
        _plan = dict(enumerate(_solve(*_read(rgb)), step))
    return _plan.get(step, (0, "所有珠子已取完。"))
