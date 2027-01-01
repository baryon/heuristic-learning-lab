"""按漏签下界分桶，并剔除同车位、时间与进度都不占优的节点。"""


def _groups():
    # 对每个未签集合 m，把其子集按漏签数分组；位 i 代表子集 i。
    groups = []
    for mask in range(64):
        row = [0] * (mask.bit_count() + 1)
        sub = mask
        while True:
            row[(mask ^ sub).bit_count()] |= 1 << sub
            if not sub:
                break
            sub = (sub - 1) & mask
        groups.append(row)
    return groups


_GROUPS = _groups()
_WITHOUT = {b: sum(1 << m for m in range(64) if not m & b)
            for b in (0, 1, 2, 4, 8, 16, 32)}


def _read(rgb, start):
    walls = points = 0
    for y in range(5):
        for x in range(5):
            pos = y * 5 + x
            red = rgb[3 * (y * 11 + start + x)]
            if red == 116:
                walls |= 1 << pos
            elif red == 255:
                points |= 1 << pos
            elif red == 79:
                car = pos
    return walls, points, car


class _Board:
    def __init__(self, view, time):
        self.walls, points, self.car = view
        self.visible = [0]
        self.tags = [0] * 25
        self.next = [None] * 25
        cells = []
        for p in range(25):
            if self.walls & (1 << p):
                continue
            cells.append(p)
            if points & (1 << p):
                self.tags[p] = len(self.visible)
                self.visible += [m | (1 << p) for m in self.visible]
            row, col = divmod(p, 5)
            neighbors = []
            for dy, dx in ((-1, 0), (0, 1), (1, 0), (0, -1)):
                y, x = row + dy, col + dx
                if 0 <= y < 5 and 0 <= x < 5 and not self.walls >> (5 * y + x) & 1:
                    neighbors.append(5 * y + x)
                else:
                    neighbors.append(p)
            self.next[p] = tuple(neighbors)
        self.mask = len(self.visible) - 1

        # 不发指令时只能覆盖空集。多一步时，把落点加入该格此前可覆盖的
        # 每个子集，保留原有子集，再对所有可选方向取并集。
        prev = [1] * 25
        self.can = [prev]
        for _ in range(time):
            arrive = [0] * 25
            for q in cells:
                b = self.tags[q]
                arrive[q] = prev[q] | ((prev[q] & _WITHOUT[b]) << b)
            prev = [0] * 25
            for p in cells:
                a, b, c, d = self.next[p]
                prev[p] = arrive[a] | arrive[b] | arrive[c] | arrive[d]
            self.can.append(prev)

    def view(self, p, mask):
        return self.walls, self.visible[mask], p


def _loss(possible, left):
    if possible & (1 << left):
        return 0
    missed = 1
    groups = _GROUPS[left]
    while not possible & groups[missed]:
        missed += 1
    return missed


def _admit(front, mask, time):
    # 同一对车位上，12 位掩码的子集关系等价于两馆各自的子集关系。
    # 已有点集更少且时间更多时，可直接照走新路线的后缀，故新状态无用。
    if front.get(mask, -1) >= time:
        return False
    discard = []
    for old, t in front.items():
        common = old & mask
        if common == old and t >= time:
            return False
        if common == mask and t <= time:
            discard.append(old)
    for old in discard:
        del front[old]
    front[mask] = time
    return True


def _search(left, right, time):
    # 低位开始，每两位存一步。没用完的步数可任意补齐。
    a, b, m, n = left.car, right.car, left.mask, right.mask
    best = m.bit_count() + n.bit_count()
    code = expanded = 0
    buckets = [[] for _ in range(best + 1)]
    first = _loss(left.can[time][a], m) + _loss(right.can[time][b], n)
    buckets[first].append((time, a, b, m, n, 0))
    fronts = [{} for _ in range(625)]
    fronts[25 * a + b][(m << 6) | n] = time
    for lower in range(first, len(buckets)):
        # 任意共同动作也是各馆的可用动作，走一步后单馆漏签下界不会降低。
        stack = buckets[lower]
        while stack and lower < best:
            t, a, b, m, n, route = stack.pop()
            # 延迟删除：更优节点可能在这个节点入队之后才出现。
            if fronts[25 * a + b].get((m << 6) | n) != t:
                continue
            if expanded >= 50000:
                return code, expanded, True
            expanded += 1
            t -= 1
            reach_l, reach_r = left.can[t], right.can[t]
            shift = 2 * (time - t - 1)
            for d in range(4):
                p, q = left.next[a][d], right.next[b][d]
                i, j = m & ~left.tags[p], n & ~right.tags[q]
                path = route | (d << shift)
                remaining = i.bit_count() + j.bit_count()
                if remaining < best:
                    best, code = remaining, path
                    if best == lower:
                        return code, expanded, False
                if t:
                    bound = _loss(reach_l[p], i) + _loss(reach_r[q], j)
                    if bound < best and _admit(fronts[25 * p + q], (i << 6) | j, t):
                        buckets[bound].append((t, p, q, i, j, path))
    return code, expanded, False


_pending = []


def decide(rgb):
    time = rgb[165::3].count(124)
    lv, rv = _read(rgb, 0), _read(rgb, 6)
    if time < 16 and _pending and _pending[-1][:3] == (time, lv, rv):
        return _pending.pop()[3], "两馆状态一致，执行已选指令。"
    _pending.clear()
    left, right = _Board(lv, time), _Board(rv, time)
    code, expanded, capped = _search(left, right, time)
    a, b, m, n = left.car, right.car, left.mask, right.mask
    for remaining in range(time, 0, -1):
        d = code & 3
        code >>= 2
        _pending.append((remaining, left.view(a, m), right.view(b, n), d))
        a, b = left.next[a][d], right.next[b][d]
        m, n = m & ~left.tags[a], n & ~right.tags[b]
        if not m and not n:
            break
    _pending.reverse()
    reason = "支配剪枝后展开%d个状态，%s可签%d点。" % (
        expanded, "达上限，" if capped else "", 12 - m.bit_count() - n.bit_count())
    return _pending.pop()[3], reason
