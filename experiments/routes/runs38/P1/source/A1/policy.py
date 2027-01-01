"""按相位对可达性做位并行搜索。"""

_STRIDE = (1, 10, 100, 1000)
_ALL = (1 << 10000) - 1
# 状态编号的第 i 个十进制位等于第 i 条带的相对位移。
_ZERO = tuple((_ALL // ((1 << (10 * s)) - 1)) * ((1 << s) - 1) for s in _STRIDE)
_NINE = tuple(m << (9 * s) for s, m in zip(_STRIDE, _ZERO))
_next = {}


def _advance(bits, i):
    wrap = bits & _NINE[i]
    return ((bits ^ wrap) << _STRIDE[i]) | (wrap >> (9 * _STRIDE[i]))


def _groups(rows, goals):
    # groups[h] 恰好覆盖已处理各带总共对准 h 处的所有组合。
    groups = [_ALL]
    links = []
    masks = []
    for i, (row, goal) in enumerate(zip(rows, goals)):
        links.append(0)
        masks.append([])
        classes = [0] * 4
        for offset in range(10):
            states = _ZERO[i] << (offset * _STRIDE[i])
            masks[i].append(row)
            if row & 512:
                links[i] |= states
            classes[bin(row & goal).count('1')] |= states
            row = (row * 2) % 1023
        merged = [0] * (len(groups) + 3)
        for k, subset in enumerate(classes):
            for old, previous in enumerate(groups):
                merged[k + old] |= subset & previous
        groups = merged
    return links, masks, groups


def _solve(rows, goals, count):
    links, masks, groups = _groups(rows, goals)
    layers = [1]
    seen = 1
    for _ in range(count):
        if groups[12] & seen:
            break
        layer = layers[-1]
        dest = 0
        for i in range(4):
            coupled = layer & links[i]
            dest |= _advance((layer ^ coupled) | _advance(coupled, (i + 1) % 4), i)
        added = dest & ~seen
        if not added:
            break
        layers.append(added)
        seen |= added
    hits = max(k for k, group in enumerate(groups) if group & seen)
    depth = next(d for d, layer in enumerate(layers) if layer & groups[hits])
    choice = layers[depth] & groups[hits]
    index = (choice & -choice).bit_length() - 1
    offsets = [(index // s) % 10 for s in _STRIDE]
    _next.clear()
    while depth:
        for i in range(4):
            # 先撤主动带，恢复动作发生前的联动判断。
            prev = offsets[:]
            prev[i] = (prev[i] - 1) % 10
            if masks[i][prev[i]] & 512:
                j = (i + 1) % 4
                prev[j] = (prev[j] - 1) % 10
            p = sum(x * s for x, s in zip(prev, _STRIDE))
            if layers[depth - 1] & (1 << p):
                before = tuple(m[a] for m, a in zip(masks, prev))
                depth -= 1
                _next[before, goals, count - depth] = i, hits
                offsets = prev
                break
        else:
            raise ValueError("回溯无前驱")
    end = tuple(row[(index // s) % 10] for s, row in zip(_STRIDE, masks))
    for left in range(1, count - len(_next) + 1):
        _next[end, goals, left] = 4, hits


def decide(rgb):
    rows = tuple(sum(1 << x for x in range(10) if rgb[b + 3*x] == 255)
                 for b in range(0, 240, 60))
    goals = tuple(sum(1 << x for x in range(10) if rgb[b + 3*x] == 70)
                  for b in range(30, 240, 60))
    count = rgb[240::3].count(240)
    key = rows, goals, count
    if key not in _next:
        _solve(*key)
    action, hits = _next[key]
    if action == 4:
        return action, "已对准%d处，空等保分。" % hits
    return action, "拉动%d号花带，按可达路径对准%d处。" % (action, hits)
