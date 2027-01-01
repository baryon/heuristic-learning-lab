"""双馆巡签。用单馆最短巡回距离剪枝，搜索共同的指令串。"""


def _read(rgb, offset):
    wall = gold = 0
    for p in range(25):
        y, x = divmod(p, 5)
        red = rgb[3 * (11 * y + x + offset)]
        if red == 116:
            wall |= 1 << p
        elif red == 255:
            gold |= 1 << p
        elif red == 79:
            car = p
    return wall, gold, car


class _Hall:
    def __init__(self, view, time):
        wall, gold, car = view
        self.wall = wall
        self.time = time
        targets = [p for p in range(25) if gold >> p & 1]
        nsets = 1 << len(targets)
        self.start = (car << 6) | (nsets - 1)
        # 用六个低位表示本次规划开始时可见的点，保留到画面坐标的映射。
        self.visible = [0]
        clear = [63] * 25
        for i, p in enumerate(targets):
            clear[p] ^= 1 << i
            self.visible += [m | (1 << p) for m in self.visible]

        adj = [None] * 25
        self.moves = [None] * 1600
        for p in range(25):
            if wall >> p & 1:
                continue
            y, x = divmod(p, 5)
            near = (p-5 if y else p, p+1 if x < 4 else p,
                    p+5 if y < 4 else p, p-1 if x else p)
            adj[p] = tuple(p if wall >> q & 1 else q for q in near)
            for mask in range(nsets):
                self.moves[(p << 6) | mask] = tuple(
                    (q << 6) | (mask & clear[q]) for q in adj[p])

        # 每个点作一次广度优先搜索，取得其到所有格的真实步数。
        self.options = [[] for _ in range(nsets)]
        for i, p in enumerate(targets):
            dist = [100] * 25
            dist[p] = 0
            queue = [p]
            for c in queue:
                for q in adj[c]:
                    if dist[q] == 100:
                        dist[q] = dist[c] + 1
                        queue.append(q)
            for mask in range(nsets):
                if mask & (1 << i):
                    after = (p << 6) | (mask ^ (1 << i))
                    self.options[mask].append((dist, after))
        self.cost = [None] * 1600
        self.miss = [None] * 1600

    def view(self, s):
        return self.wall, self.visible[s & 63], s >> 6

    def lengths(self, s):
        """第 k 项为单独控制该车再签至少 k 点所需的最短距离。"""
        cached = self.cost[s]
        if cached is not None:
            return cached
        p, mask = divmod(s, 64)
        count = mask.bit_count()
        result = [0] + [1000] * count
        for dist, after in self.options[mask]:
            d = dist[p]
            tail = self.lengths(after)
            for k in range(count):
                candidate = d + tail[k]
                if candidate < result[k + 1]:
                    result[k + 1] = candidate
        self.cost[s] = result
        return result

    def lower(self, s):
        """按剩余时间索引，返回即使单独控制该车也至少会漏掉的点数。"""
        table = self.miss[s]
        if table is None:
            lens = self.lengths(s)
            n = len(lens) - 1
            table = []
            for k in range(n):
                table.extend([n - k] * (lens[k + 1] - lens[k]))
            table.extend([0] * (self.time + 1 - len(table)))
            self.miss[s] = table
        return table

    def nearest(self, s, nxt):
        if (s ^ nxt) & 63:
            return 0
        return self.lengths(nxt)[1] if s & 63 else 20


def _remaining(l, r):
    return (l & 63).bit_count() + (r & 63).bit_count()


def _greedy(left, right, time):
    l, r = left.start, right.start
    route = []
    for _ in range(time):
        if not _remaining(l, r):
            break
        best = (21, 41)
        for d in range(4):
            a = left.nearest(l, left.moves[l][d])
            b = right.nearest(r, right.moves[r][d])
            key = min(a, b), a + b
            if key < best:
                best, move = key, d
        route.append(move)
        l, r = left.moves[l][move], right.moves[r][move]
    return route, _remaining(l, r)


def _plan(left, right, time):
    fallback, missed = _greedy(left, right, time)
    start_l, start_r = left.start, right.start
    expanded = 0
    cap = 50000
    path = []

    def visit(l, r, t):
        nonlocal expanded
        if _remaining(l, r) <= allowed:
            return True
        # 同一位置及未签点集，有更多剩余时间的节点可覆盖当前分支。
        key = (l << 11) | r
        if visited.get(key, 0) >= t or expanded >= cap:
            return False
        visited[key] = t
        expanded += 1
        children = []
        for d in range(4):
            a, b = left.moves[l][d], right.moves[r][d]
            if a == l and b == r:
                continue
            bound = left.lower(a)[t - 1] + right.lower(b)[t - 1]
            if bound <= allowed:
                children.append((bound, _remaining(a, b), d, a, b))
        children.sort()
        for _, _, d, a, b in children:
            path.append(d)
            if visit(a, b, t - 1):
                return True
            path.pop()
            if expanded >= cap:
                break
        return False

    minimum = left.lower(start_l)[time] + right.lower(start_r)[time]
    for allowed in range(minimum, missed):
        visited = {}
        if visit(start_l, start_r, time):
            return path + [0] * (time - len(path)), expanded
        if expanded >= cap:
            break
    return fallback, expanded


# 仅保存本局计划中尚未执行的动作，每一步都要核对完整可见局面。
_pending = []


def decide(rgb):
    time = rgb[165::3].count(124)
    lv, rv = _read(rgb, 0), _read(rgb, 6)
    if time == 16 or not _pending or _pending[-1][:3] != (time, lv, rv):
        _pending.clear()
        left, right = _Hall(lv, time), _Hall(rv, time)
        route, expanded = _plan(left, right, time)
        l, r = left.start, right.start
        for i, d in enumerate(route):
            _pending.append((time - i, left.view(l), right.view(r), d))
            l, r = left.moves[l][d], right.moves[r][d]
            if not _remaining(l, r):
                break
        _pending.reverse()
        reason = "联合搜索展开%d个状态，路线可签%d点。" % (expanded, 12 - _remaining(l, r))
    else:
        reason = "画面符合预期，继续双馆联合路线。"
    return _pending.pop()[3], reason
