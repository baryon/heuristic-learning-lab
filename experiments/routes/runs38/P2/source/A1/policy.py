# 第 p 位表示相位 p。各带的相位依次占十进制从低到高的一位。
_FULL = (1 << 10000) - 1
_UNIT = (1, 10, 100, 1000)


def _digits(u):
    column = _FULL // ((1 << (10*u)) - 1) * ((1 << u) - 1)
    return tuple(column << (u*i) for i in range(10))


_COLUMN = tuple(_digits(u) for u in _UNIT)
_queue = []


def _advance(bits, i):
    last = _COLUMN[i][9]
    u = _UNIT[i]
    return ((bits & (_FULL ^ last)) << u) | ((bits & last) >> (9*u))


def _masks(pins, holes):
    links = []
    scores = [_FULL]
    for i in range(4):
        groups = [0] * 4
        link = 0
        for k, column in enumerate(_COLUMN[i]):
            count = (pins[i] & holes[i]).bit_count()
            groups[count] |= column
            if pins[i] & 512:
                link |= column
            pins[i] = (pins[i] << 1 & 1023) | (pins[i] >> 9)
        links.append(link)
        combined = [0] * (len(scores) + 3)
        for s, mask in enumerate(scores):
            for increment, subset in enumerate(groups):
                combined[s + increment] |= mask & subset
        scores = combined
    return links, scores


def _layers(links, goal, limit):
    levels = [1]
    seen = 1
    for _ in range(limit):
        if seen & goal:
            break
        new = 0
        front = levels[-1]
        for i, linked in enumerate(links):
            both = front & linked
            new |= _advance(front ^ both, i)
            new |= _advance(_advance(both, i), (i + 1) % 4)
        levels.append(new & ~seen)
        seen |= new
    return levels, seen


def _previous(p, i):
    u = _UNIT[i]
    return p - u if (p // u) % 10 else p + 9*u


def _restore(levels, end, links):
    path = []
    for layer in reversed(levels[:-1]):
        for i in range(4):
            prev = _previous(end, i)
            # 逆推主动带后即可判断是否发生了联动。
            if (links[i] >> prev) & 1:
                prev = _previous(prev, (i + 1) % 4)
            if (layer >> prev) & 1:
                path.append(i)
                end = prev
                break
    return path


def _plan(rgb, limit):
    rows = [sum(1 << j for j, red in enumerate(rgb[i:i+30:3]) if red != 32)
            for i in range(0, 240, 30)]
    links, scores = _masks(rows[::2], rows[1::2])
    levels, seen = _layers(links, scores[12], limit)
    hits = 12
    while not scores[hits] & seen:
        hits -= 1
    for t, layer in enumerate(levels):
        candidates = layer & scores[hits]
        if candidates:
            end = candidates.bit_length() - 1
            rev = _restore(levels[:t+1], end, links)
            return [(4, hits)] * (limit - t) + [(a, hits) for a in rev]


def decide(rgb):
    left = rgb[240::3].count(240)
    if not left:
        return 4, "已结束。"
    if len(_queue) != left:
        _queue[:] = _plan(rgb, left)
    action, hits = _queue.pop()
    if action == 4:
        return 4, f"已对准{hits}处，空等保持。"
    return action, f"拉动{action}号带，按可达路径最终能对准{hits}处。"
