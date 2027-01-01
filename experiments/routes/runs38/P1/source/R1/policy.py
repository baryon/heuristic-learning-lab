"""每一位表示四条花带的一组相位，逐层并行求出全部可达相位。"""

_STRIDE = (1, 10, 100, 1000)
_ALL = (1 << 10000) - 1


def _phase(stride):
    # 目标相位每十段出现一次，每段有 stride 位。
    zero = ((1 << stride) - 1) * (_ALL // ((1 << (10 * stride)) - 1))
    return tuple(zero << (j * stride) for j in range(10))


_PHASE = tuple(_phase(s) for s in _STRIDE)
_pending = {}


def _read(rgb, start, color):
    return sum(1 << j for j in range(10) if rgb[start + 3 * j] == color)


def _advance(bits, i):
    last = _PHASE[i][9]
    step = _STRIDE[i]
    return ((bits & ~last) << step) | ((bits & last) >> (9 * step))


def _plan(bands, goals, left):
    masks = []
    linked = []
    score = [0] * 4
    # 把每个相位的对准总数按二进制位分别存为四个位集。
    for i, band in enumerate(bands):
        row = []
        lo = hi = trigger = 0
        for states in _PHASE[i]:
            row.append(band)
            hits = (band & goals[i]).bit_count()
            if hits & 1:
                lo |= states
            if hits & 2:
                hi |= states
            if band & 512:
                trigger |= states
            band = ((band << 1) & 1023) | (band >> 9)
        masks.append(row)
        linked.append(trigger)
        for j, carry in enumerate((lo, hi)):
            while carry:
                score[j], carry = score[j] ^ carry, score[j] & carry
                j += 1

    layers = [1]
    seen = 1
    perfect = score[2] & score[3]
    for _ in range(left):
        current = layers[-1]
        if current & perfect:
            break
        nxt = 0
        for i in range(4):
            # 先按动作之前的第九列选择联动，再把主动带右移。
            carried = _advance(current & linked[i], (i + 1) % 4)
            nxt |= _advance((current & ~linked[i]) | carried, i)
        nxt &= ~seen
        if not nxt:
            break
        layers.append(nxt)
        seen |= nxt

    # 从最高有效位往下筛选，保留所有等分最优状态。
    value = 0
    for j in range(3, -1, -1):
        candidates = seen & score[j]
        if candidates:
            seen = candidates
            value += 1 << j
    for depth, layer in enumerate(layers):
        candidates = layer & seen
        if candidates:
            break
    index = (candidates & -candidates).bit_length() - 1
    pos = [(index // s) % 10 for s in _STRIDE]
    state = tuple(masks[i][pos[i]] for i in range(4))
    _pending.clear()
    for remaining in range(1, left - depth + 1):
        _pending[(state, goals, remaining)] = (4, value)
    # 每种拉动均为一一映射。逆推主动带后即可确认邻带是否需回退。
    for d in range(depth, 0, -1):
        for i in range(4):
            prev = pos.copy()
            prev[i] = (prev[i] - 1) % 10
            if masks[i][prev[i]] & 512:
                j = (i + 1) % 4
                prev[j] = (prev[j] - 1) % 10
            index = prev[0] + 10 * prev[1] + 100 * prev[2] + 1000 * prev[3]
            if layers[d - 1] & (1 << index):
                pos = prev
                state = tuple(masks[k][pos[k]] for k in range(4))
                _pending[(state, goals, left - d + 1)] = (i, value)
                break
    if not left:
        return 4, value
    return _pending[(bands, goals, left)]


def decide(rgb):
    bands = tuple(_read(rgb, y, 255) for y in range(0, 240, 60))
    goals = tuple(_read(rgb, y, 70) for y in range(30, 240, 60))
    left = rgb[240:261:3].count(240) + rgb[270:291:3].count(240)
    key = bands, goals, left
    if key in _pending:
        action, value = _pending[key]
    else:
        action, value = _plan(*key)
    if action == 4:
        return 4, "已达到最高的%d处对准，空等保分。" % value
    return action, "拉动%d号带，按最短路径实现%d处对准。" % (action, value)
