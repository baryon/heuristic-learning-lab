# 用十位整数直接保存每一条带上的凸钉，状态为四条带的元组。
_RIGHT = tuple((v << 1 & 1023) | (v >> 9) for v in range(1024))
_LEFT = tuple((v >> 1) | ((v & 1) << 9) for v in range(1024))
_queue = []


def _edges(board, reverse):
    # 动作后的第 0 格是否有钉，等同动作前第 9 格是否有钉。
    turn, trigger = (_LEFT, 1) if reverse else (_RIGHT, 512)
    a, b, c, d = board
    aa, bb, cc, dd = turn[a], turn[b], turn[c], turn[d]
    return ((aa, bb if a & trigger else b, c, d),
            (a, bb, cc if b & trigger else c, d),
            (a, b, cc, dd if c & trigger else d),
            (aa if d & trigger else a, b, c, dd))


def _terminal_choices(board, sample):
    groups = []
    for band, goal in zip(board, sample):
        options = [[] for _ in range(4)]
        for _ in range(10):
            options[(band & goal).bit_count()].append(band)
            band = _RIGHT[band]
        groups.append(options)
    return groups


def _ends(groups, hits, prefix=()):
    i = len(prefix)
    if i == 4:
        yield prefix
        return
    low = max(0, hits - 3 * (3-i))
    for s in range(low, min(3, hits)+1):
        for band in groups[i][s]:
            yield from _ends(groups, hits-s, prefix + (band,))


def _front(board, limit):
    paths = {board: ()}
    layer = [board]
    for _ in range(limit):
        new = []
        for current in layer:
            for action, nxt in enumerate(_edges(current, False)):
                if nxt not in paths:
                    paths[nxt] = paths[current] + (action,)
                    new.append(nxt)
        layer = new
    return paths


def _connect(front, goals, limit):
    # 每条逆边对应一个从前驱走向当前状态的合法动作。
    tail = {}
    for goal in goals:
        if goal in front:
            return front[goal]
        tail[goal] = ()
    layer = list(tail)
    for _ in range(limit):
        new = []
        for current in layer:
            for action, prev in enumerate(_edges(current, True)):
                if prev in tail:
                    continue
                suffix = (action,) + tail[current]
                if prev in front:
                    return front[prev] + suffix
                tail[prev] = suffix
                new.append(prev)
        if not new:
            break
        layer = new


def _solve(board, sample, left):
    # 空等可补齐两段中省下的步数，无需再额外展开。
    cut = left // 2
    front = _front(board, cut)
    choices = _terminal_choices(board, sample)
    for hits in range(12, -1, -1):
        path = _connect(front, _ends(choices, hits), left-cut)
        if path is not None:
            return [(4, hits)] * (left-len(path)) + [(i, hits) for i in reversed(path)]


def decide(rgb):
    left = rgb[240::3].count(240)
    if left == 0:
        return 4, "步数已用尽。"
    if len(_queue) != left:
        rows = tuple(sum(1 << x for x in range(10) if rgb[y+3*x] in (255, 70))
                     for y in range(0, 240, 30))
        _queue[:] = _solve(rows[::2], rows[1::2], left)
    action, hits = _queue.pop()
    if action == 4:
        return 4, f"已达最高对准数{hits}，保持不动。"
    return action, f"拉动{action}号带，沿双向搜索找到的路线对准{hits}处。"
