# 第六拍以后每一步的简化信息集只含当拍。用整数同时保存达标次数和
# 终局总分，按 2500 的剩余拍数次方作分母。总分不可能溢入次数。
_UNIT = 101 * 2500 ** 20


def _avg(wait, curves):
    # 给定几台机各分值对应的有序效用，算本拍最优效用的加权和。
    floor = max([wait] + [z[0] for z in curves])
    events = [(v, r) for z in curves if z[-1] > floor
              for r, v in enumerate(z, 1) if v > floor]
    events.sort(reverse=True)
    independent, shared = 625*floor, 5*floor
    left, rank = 625, 6
    for v, r in events:
        # 独立部分，未被前面事件覆盖的每台机分值都是连续前缀。
        mass = left // r
        independent += mass * (v - floor)
        left -= mass
        # 同分部分，每个刻度第一次出现即是它能取的最大值。
        if r < rank:
            shared += v - floor
            rank = r
    return 3 * independent + 125 * shared


@functools.lru_cache(None)
def _risk(n, c, need):
    if not n:
        return _UNIT * (need <= 0) + 76 - need
    moves = _moves(c)
    wait = _risk(n-1, moves[0][1], need)
    curves = [tuple(_risk(n-1, d, need-x) for x in range(1,6))
              for _, d in moves[1:]]
    return _avg(wait, curves)


def _combine(a, b):
    if a >= b:
        a, b = b, a
    if a[-1] <= b[0]:
        return b
    return tuple(map(max, a, b))


def _make_col(row, n, expose):
    # 固定第五拍动作。由第四拍各机的分值算出第五拍的效用曲线。
    empty = (-1,) * (5 if expose else 1)
    col = [empty]
    for k, paths in enumerate(row):
        if not paths:
            if k:
                col = [v for v in col for _ in range(5)]
            continue
        # 第三拍动作尚未承诺，可依第四、五拍两者的实现值选定。
        first, last = bool(k)+expose, 5*(bool(k)+expose)
        values = tuple(max(_risk(n, state, need-t) for state, need in paths)
                       for t in range(first, last+1))
        seq = tuple(values[i:i+len(empty)] for i in range(5 if k else 1))
        if not k:
            col = [seq[0]]
        else:
            merged = {v: tuple(_combine(v, q) for q in seq) for v in set(col)}
            col = [q for v in col for q in merged[v]]
    return col


def _pressure(c, future, n, need, columns, means):
    y, z = future
    best = [-1] * 625
    for a, ca in _moves(c):
        table = [[[] for _ in range(5)] for _ in range(5)]
        for b, cb in _moves(ca):
            left = need - y[a] - z[b]
            for k, ck in _moves(cb):
                for j, cj in _moves(ck):
                    table[j][k].append((cj, left))
        cols = []
        for j, row in enumerate(table):
            key = bool(j), tuple(map(tuple, row))
            if key not in columns:
                columns[key] = _make_col(row, n-5, bool(j))
            cols.append(columns[key])
        for i, group in enumerate(zip(*cols)):
            val = means.get(group)
            if val is None:
                means[group] = val = _avg(group[0][0], group[1:])
            if val > best[i]:
                best[i] = val
    return sum(w*v for (_,w), v in zip(_draws(True), best))
