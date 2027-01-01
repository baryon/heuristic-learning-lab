"""串珠换纹。以列进度为序，向前传播带最优路径的分数。"""

_COLORS = tuple(bytes.fromhex(s) for s in ("FF6961", "FFD166", "40D6A0", "64ADFF"))
_PATTERNS = (0b111111111, 0b010111010, 0b101010101, 0b111010010)
_PREV = tuple(bytes.fromhex(s) for s in ("596882", "53E4E4", "FF9F48"))
_NAMES = ("无匹配", "同色", "同纹")
_UNIT = 1 << 32
_STRIDE = (1, 5, 25, 125)
_plan = {}


def _link(a, b):
    color = a // 4 == b // 4
    shape = a % 4 == b % 4
    if color == shape:
        return 0
    return 1 if color else 2


_LINK = tuple(tuple(_link(i, j) for j in range(16)) for i in range(16))


def _read(rgb, x, y):
    i = 3 * (x + 21*y)
    color = rgb[i:i+3]
    if color == b"\x10\x18\x27":
        return None
    mask = 0
    for dy in (-63, 0, 63):
        for dx in (-3, 0, 3):
            j = i + dy + dx
            mask = mask*2 + (rgb[j:j+3] == color)
    return 4*_COLORS.index(color) + _PATTERNS.index(mask)


def _solve(cols, start, prev):
    lengths = tuple(map(len, cols))
    end = sum(n*w for n, w in zip(lengths, _STRIDE))
    count = sum(lengths)
    # 高位为原始分，低32位是按步拼接的反向列号，平分时选字典序最小的路径。
    penalty = 2*_UNIT
    bonus = 6*_UNIT
    table = [{} for _ in range(end+1)]
    table[0][start] = (0, -penalty*(prev == 1), -penalty*(prev == 2))
    for i in range(end):
        states = table[i]
        if not states:
            continue
        pos = tuple(i//w % 5 for w in _STRIDE)
        shift = 2 * (count - sum(pos) - 1)
        for col, k in enumerate(pos):
            if k == lengths[col]:
                continue
            bead = cols[col][k]
            dest = table[i + _STRIDE[col]]
            tag = (3-col) << shift
            links = _LINK[bead]
            # 前缀已扣除将要重复的接法所少得的两分。无匹配重新开始。
            for tail, values in states.items():
                link = links[tail]
                val = values[link] + (bonus if link else 0) + tag
                color = val - penalty if link == 1 else val
                shape = val - penalty if link == 2 else val
                old = dest.get(bead)
                if old is None:
                    dest[bead] = (val, color, shape)
                elif val > old[0] or color > old[1] or shape > old[2]:
                    dest[bead] = (max(val, old[0]), max(color, old[1]), max(shape, old[2]))
        states.clear()
    best = max(values[0] for values in table[end].values())
    remaining = best // _UNIT
    pos = [0]*4
    tail = start
    route = []
    for shift in range(2*count-2, -1, -2):
        c = 3 - ((best >> shift) & 3)
        bead = cols[c][pos[c]]
        pos[c] += 1
        link = _LINK[tail][bead]
        gain = (4 if link == prev else 6) if link else 0
        route.append((c, f"{_NAMES[link]}得{gain}分，含本步最多可得{remaining}原始分。"))
        remaining -= gain
        tail, prev = bead, link
    return route


def decide(rgb):
    global _plan
    step = rgb[1644:1692:3].count(241)
    if step == 0 or step not in _plan:
        cols = []
        for x in (2, 7, 12, 17):
            col = []
            for y in (7, 12, 17, 22):
                bead = _read(rgb, x, y)
                if bead is None:
                    break
                col.append(bead)
            cols.append(col)
        p = 3*(2*21+17)
        route = _solve(cols, _read(rgb, 2, 2), _PREV.index(rgb[p:p+3]))
        _plan = dict(enumerate(route, step))
    return _plan.get(step, (0, "已无剩余珠。"))
