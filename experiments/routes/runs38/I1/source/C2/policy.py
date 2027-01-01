"""以相对满分的最小损失选列，同分时减少零分步数。"""
from functools import lru_cache


_EMPTY = b"\x10\x18\x27"
_LINK = {b"\x59\x68\x82": 0, b"\x53\xe4\xe4": 1, b"\xff\x9f\x48": 2}
_NAMES = ("无匹配", "同色", "同纹")
_STRIDES = (1, 5, 25, 125)
_plan = {}


def _read(rgb):
    def bead(x, y):
        p = (21*y+x)*3
        color = rgb[p:p+3]
        if color == _EMPTY:
            return None
        # 左上、正上、正左三个点即可区分四种纹样。
        mask = (4*(rgb[p-66:p-63] == color) +
                2*(rgb[p-63:p-60] == color) + (rgb[p-3:p] == color))
        return color, mask

    cols = []
    for x in (2, 7, 12, 17):
        col = []
        for y in (7, 12, 17, 22):
            top = bead(x, y)
            if top is None:
                break
            col.append(top)
        cols.append(tuple(col))
    p = 3*(2*21+17)
    return tuple(cols), bead(2, 2), _LINK[rgb[p:p+3]]


def _link(a, b):
    if a[0] == b[0]:
        return 0 if a[1] == b[1] else 1
    return 2 if a[1] == b[1] else 0


def _solve(cols, tail, prev):
    # 一份损失为两分。零分步数至多16，按17进位，最低两位仅放列号。
    repeat = 17*4
    miss = 3*repeat + 4
    lengths = tuple(map(len, cols))
    end = sum(w*n for w, n in zip(_STRIDES, lengths))

    @lru_cache(None)
    def best(progress, last):
        if progress == end:
            return (0, 0, 0)
        neutral = color = shape = 1 << 20
        for c, w in enumerate(_STRIDES):
            k = progress//w % 5
            if k == lengths[c]:
                continue
            bead = cols[c][k]
            link = _link(last, bead)
            future = best(progress+w, bead)[link]
            cost = (future & ~3) + c
            if not link:
                cost += miss
            if cost < neutral:
                neutral = cost
            a = cost + repeat if link == 1 else cost
            b = cost + repeat if link == 2 else cost
            if a < color:
                color = a
            if b < shape:
                shape = b
        return neutral, color, shape

    plan = {}
    progress = 0
    remaining = sum(lengths)
    while remaining:
        value = best(progress, tail)[prev]
        c = value & 3
        attainable = 6*remaining - 2*((value >> 2)//17)
        bead = cols[c][0]
        link = _link(tail, bead)
        gain = 0 if not link else (4 if prev == link else 6)
        reason = f"{_NAMES[link]}得{gain}分，含本步最多{attainable}原始分，最优时最少{(value >> 2)%17}步零分。"
        plan[(cols,tail,prev)] = (c, reason)
        cols = cols[:c] + (cols[c][1:],) + cols[c+1:]
        tail, prev = bead, link
        progress += _STRIDES[c]
        remaining -= 1
    best.cache_clear()
    return plan


def decide(rgb):
    global _plan
    state = _read(rgb)
    if state not in _plan:
        _plan = _solve(*state)
    return _plan.get(state, (0, "已无剩余珠。"))
