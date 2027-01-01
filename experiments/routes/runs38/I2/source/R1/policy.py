"""每种列深和串尾列只需保留最优前缀和一个不同接法的并列前缀。"""

_places = (1, 5, 25, 125)
_arcs = [
    tuple((i + w, c, 4 * c + i // w % 5)
          for c, w in enumerate(_places) if i // w % 5 < 4)
    for i in range(625)
]
_plan = []


def _read(rgb, x, y):
    p = 3 * (21 * y + x) + 1
    # 四种珠子的绿色分量各异，背景为 24。
    color = rgb[p]
    if color == 24:
        return None
    shape = (rgb[p - 66] == color, rgb[p - 63] == color, rgb[p - 3] == color)
    return color, shape


def _link(old, new):
    same_c = old[0] == new[0]
    same_s = old[1] == new[1]
    if same_c == same_s:
        return 0
    return 1 if same_c else 2


def _solve(rgb):
    beads = []
    initial = 0
    for c, w in enumerate(_places):
        x = 2 + 5 * c
        col = [_read(rgb, x, y) for y in (7, 12, 17, 22)]
        used = col.count(None)
        initial += used * w
        beads.extend([None] * used + col[:4 - used])
    tail = _read(rgb, 2, 2)
    mode = {228: 1, 159: 2}.get(rgb[3 * (21 * 2 + 17) + 1], 0)
    if initial == 624:
        return []
    links = [[_link(a, b) if a and b else 0 for b in beads] for a in beads + [tail]]
    entries = [[None] * 4 for i in range(625)]
    entries[initial][0] = [0, mode, 0, None, 16]
    # 记录依次为原始分、上次接法、路径、异接法并列路径、末珠编号。
    for i in range(initial, 624):
        for record in entries[i]:
            if not record:
                continue
            score, old, path, other, last = record
            for j, c, bead in _arcs[i]:
                kind = links[last][bead]
                use_other = kind and old == kind and other is not None
                gain = (6 if old != kind or use_other else 4) if kind else 0
                total = score + gain
                best = entries[j][c]
                if best is None or total > best[0]:
                    steps = ((other if use_other else path) << 2) | c
                    entries[j][c] = [total, kind, steps, None, bead]
                elif total == best[0] and kind != best[1] and best[3] is None:
                    best[3] = ((other if use_other else path) << 2) | c
    score, _, path, _, _ = max((e for e in entries[624] if e), key=lambda e: e[0])
    result = []
    depth = [initial // w % 5 for w in _places]
    for k in range(15 - sum(depth), -1, -1):
        move = (path >> (2 * k)) & 3
        new = beads[4 * move + depth[move]]
        depth[move] += 1
        kind = _link(tail, new)
        gain = (4 if kind == mode else 6) if kind else 0
        result.append((move, ('换珠', '同色', '同纹')[kind] +
                       '，本步得%d分，含本步余程最高%d原始分。' % (gain, score)))
        score -= gain
        mode, tail = kind, new
    return result


def decide(rgb):
    if not _plan or rgb[3 * (21 * 26 + 2)] != 241:
        _plan[:] = reversed(_solve(rgb))
    if not _plan:
        return 0, '已取完全部珠子。'
    return _plan.pop()
