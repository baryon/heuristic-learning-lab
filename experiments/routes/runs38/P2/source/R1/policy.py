# 位编号由四个右移量按十进制拼出，0 号花带占个位。
_UNIT = (1, 10, 100, 1000)
_ALL = (1 << 10000) - 1
_DIGIT = []
for u in _UNIT:
    base = (_ALL // ((1 << (u * 10)) - 1)) * ((1 << u) - 1)
    _DIGIT.append(tuple(base << (k*u) for k in range(10)))
_KEEP = tuple(_ALL ^ row[9] for row in _DIGIT)
_pending = []


def _turn(group, i):
    u = _UNIT[i]
    return ((group & _KEEP[i]) << u) | ((group & _DIGIT[i][9]) >> (9*u))


def _layers(triggers, perfect, remaining):
    layer = seen = 1
    layers = [layer]
    for _ in range(remaining):
        if layer & perfect:
            break
        moved = 0
        for i, trigger in enumerate(triggers):
            linked = layer & trigger
            other = _turn(linked, (i+1) % 4)
            moved |= _turn((layer ^ linked) | other, i)
        layer = moved & ~seen
        if not layer:
            break
        layers.append(layer)
        seen |= layer
    return layers, seen


def _best(scores, candidates):
    # 每条带贡献两个二进制位。用掩码在各状态独立做加法。
    bits = [0, 0, 0, 0]
    for i, values in enumerate(scores):
        for j in range(2):
            carry = sum(mask for mask, value in zip(_DIGIT[i], values) if (value >> j) & 1)
            while carry:
                carry, bits[j] = bits[j] & carry, bits[j] ^ carry
                j += 1
    hits = 0
    for j in (3, 2, 1, 0):
        if candidates & bits[j]:
            candidates &= bits[j]
            hits |= 1 << j
    return hits, candidates


def _plan(bands, targets, remaining):
    turns = []
    scores = []
    triggers = []
    perfect = _ALL
    for i, (band, target) in enumerate(zip(bands, targets)):
        cycle = [band[-k:] + band[:-k] for k in range(10)]
        turns.append(cycle)
        holes = [j for j in range(10) if target[j] == 70]
        values = [sum(row[j] == 255 for j in holes) for row in cycle]
        scores.append(values)
        perfect &= sum(mask for mask, v in zip(_DIGIT[i], values) if v == 3)
        triggers.append(sum(mask for mask, row in zip(_DIGIT[i], cycle) if row[9] == 255))

    layers, seen = _layers(triggers, perfect, remaining)
    if perfect & seen:
        hits, winners = 12, perfect
    else:
        hits, winners = _best(scores, seen)
    depth = next(j for j, layer in enumerate(layers) if layer & winners)
    best = layers[depth] & winners
    pos = (best & -best).bit_length() - 1

    def state(p):
        return tuple(turns[i][p // u % 10] for i, u in enumerate(_UNIT))

    wait = (state(pos), targets, 4, f"已达最高对准数{hits}，空等保持。")
    pending = [wait] * (remaining - depth)
    for j in range(depth, 0, -1):
        for i, u in enumerate(_UNIT):
            # 先撤销主动带的转动，再检查动作前的联动条件。
            p = pos + (9*u if pos // u % 10 == 0 else -u)
            if triggers[i] & (1 << p):
                v = _UNIT[(i+1) % 4]
                p += 9*v if p // v % 10 == 0 else -v
            if layers[j-1] & (1 << p):
                pending.append((state(p), targets, i, f"拉动{i}号带，含本步再拉{j}次可对准{hits}处。"))
                pos = p
                break
    return pending


def decide(rgb):
    bands = tuple(rgb[start:start+30:3] for start in range(0, 240, 60))
    targets = tuple(rgb[start:start+30:3] for start in range(30, 240, 60))
    remaining = rgb[240:300:3].count(240)
    if remaining == 0:
        return 4, "步数已经用完。"
    if len(_pending) != remaining or _pending[-1][:2] != (bands, targets):
        _pending[:] = _plan(bands, targets, remaining)
    return _pending.pop()[2:]
