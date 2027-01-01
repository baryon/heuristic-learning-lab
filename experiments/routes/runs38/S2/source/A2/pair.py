@functools.lru_cache(None)
def _usable(m):
    # 按首拍可用机总数边缘化。独立部分可忽略其余机的分值。
    if m == 0:
        return (((), 2500),)
    return tuple((xs, 3 * 5**(4-m) + 125 * (min(xs) == max(xs)))
                 for xs in itertools.product(range(1,6), repeat=m))


def _linear(z, unit):
    # 曲线等差且步长固定，直接生成高于保证值的分布事件。
    floor = max(z[0], max(z[1:]) + unit)
    events = []
    for x in z[1:]:
        v = x + 5*unit
        for r in range(5,1,-1):
            if v <= floor:
                break
            events.append((v, r))
            v -= unit
    events.sort(reverse=True)
    left, rank = 625, 6
    total = 2500*floor
    for v, r in events:
        mass = left // r
        left -= mass
        total += (3*mass + 125*(r < rank))*(v-floor)
        if r < rank:
            rank = r
    return total


@functools.lru_cache(None)
def _pair(n, c):
    if n < 2:
        return _points(n,c)
    den = 2500**(n-2)
    moves = _moves(c)
    ignore = -200 * den
    # 行是第二拍动作，列是首拍可用动作。每格保留后续分组最优值。
    rows = [[ignore]*len(moves) for _ in range(5)]
    for i, (_,d) in enumerate(moves):
        for j,state in _moves(d):
            rows[j][i] = _pair(n-2,state)
    draws = _usable(len(moves)-1)
    cols = []
    for row in rows:
        values = [row[0]]
        for offset in row[1:]:
            vals = tuple(offset + x*den for x in range(1,6))
            values = [v if v > w else w for v in values for w in vals]
        cols.append(values)
    return sum(w*_linear(z, den) for (_,w), z in zip(draws,zip(*cols)))


@functools.lru_cache(None)
def _corrected(n, c, need):
    # 对目标作均值平移，余数部分插值。所有路径统一多乘 2500**n。
    den = 2500**n
    diff = _pair(n,c) - _points(n,c)
    whole, part = divmod(diff, den)
    v = _risk(n,c,need-whole)
    if not part:
        return den*v
    return (den-part)*v + part*_risk(n,c,need-whole-1)
