"""按帧解码，规划三个可见分值和接下来两次决策将看见的随机分值。"""
import itertools
import functools


@functools.lru_cache(None)
def _moves(c):
    # 同一冷却状态只需考虑等待和可用相机。
    down = tuple(max(0, k - 1) for k in c)
    return ((0, down),) + tuple(
        (i, down[:i-1] + (i,) + down[i:])
        for i in range(1, 5) if not c[i-1])


def _mean(z, stress):
    # z[0] 为等待收益，z[i] 是选 i 后除该拍分值外的总收益。
    # 独立部分对最大值的阶梯状分布函数积分。
    best = max(z[1:])
    if z[0] >= best + 5:
        return z[0]
    floor = max(z[0], best + 1)
    events = []
    p = 1.0
    for b in z[1:]:
        if b + 5 <= floor:
            continue
        k = max(1, int(floor - b))
        p *= k / 5
        for r in range(k + 1, 6):
            events.append((b + r, r))
    events.sort()
    value = best + 5
    last = floor
    for point, k in events:
        value -= (point - last) * p
        p *= k / (k - 1)
        last = point
    if stress:
        common = sum(max(z[0], best + x) for x in range(1, 6)) / 5
        return (3 * value + common) / 4
    return value


@functools.lru_cache(None)
def _tail(n, c, stress):
    # 规划第五拍之后的近似，假定后续每拍只观察当拍分值再决策。
    if not n:
        return 0
    z = [-1000] * 5
    for a, d in _moves(c):
        z[a] = _tail(n-1, d, stress)
    return _mean(z, stress)


def _finish(z, need, stress):
    # 剩一个未知拍。各照相机分值有 5 种，统一用 2500 作分母。
    low = max(z[0], max(z[1:]) + 1)
    high = max(z[0], max(z[1:]) + 5)
    wins = 2500 if need <= low else 0
    total = 2500 * low
    for target in range(low + 1, high + 1):
        miss = 1
        common = 5
        for v in z[1:]:
            count = min(5, target - v - 1)
            miss *= count
            common = min(common, count)
        mass = 2500 - (3 * miss + 125 * common if stress else 4 * miss)
        if target == need:
            wins = mass
        total += mass
    return wins, total


@functools.lru_cache(None)
def _draws(stress):
    return tuple(((0,)+x, 3 + 125 * (min(x) == max(x)) if stress else 4)
                 for x in itertools.product(range(1,6), repeat=4))


def _column(row):
    # 对第四拍 625 种组合一次求出各自最好的前缀分数。
    wait, a, b, c, d = row
    return tuple(max(wait, a+x, b+y, c+z, d+w)
                 for (_,x,y,z,w), _ in _draws(False))


def _five(c, future, n, need, stress, columns, means):
    # 当前动作已固定，在看到第四拍后才须定第二拍。
    # 给定第二、四、五拍动作，预先最大化第三拍及之后的收益。
    y, z = future
    seen = {} if n == 5 else means
    best = [(-1,-1)] * 625
    for a, ca in _moves(c):
        table = [[-1000]*5 for _ in range(5)]
        for b, cb in _moves(ca):
            gain = y[a] + z[b]
            for k, ck in _moves(cb):
                for j, cj in _moves(ck):
                    value = gain + _tail(n-5, cj, stress)
                    if value > table[j][k]:
                        table[j][k] = value
        cols = []
        for row in table:
            key = tuple(row)
            if key not in columns:
                columns[key] = _column(row)
            cols.append(columns[key])
        # 到第三次行动前，第五拍也已揭示。对这次揭示先取期望，
        # 对第四拍分值相同的情况，再最大化第二拍的行动价值。
        for i, offsets in enumerate(zip(*cols)):
            val = seen.get(offsets)
            if val is None:
                if n == 5:
                    val = _finish(offsets, need, stress)
                else:
                    val = (0, _mean(offsets, stress))
                seen[offsets] = val
            if val > best[i]:
                best[i] = val
    wins = total = 0
    for (_, weight), (w, v) in zip(_draws(stress), best):
        wins += weight * w
        total += weight * v
    return (wins, total) if n == 5 else (0, total / 2500)


def _option(c, future, n, need, stress, columns, means):
    if n >= 5:
        return _five(c, future, n, need, stress, columns, means)
    # 合并相同冷却的前缀。
    layer = {c: 0}
    for values in future:
        nxt = {}
        for state, score in layer.items():
            for a, d in _moves(state):
                new = score + values[a]
                if new > nxt.get(d, -1):
                    nxt[d] = new
        layer = nxt
    if n <= 3:
        return 0, max(layer.values())
    # 当前决策时未知的第四拍会在下一次决策前揭示。
    # 以第四拍所选相机分组，上面两拍的最优安排可依赖这次揭示。
    z = [-1000] * 5
    for state, score in layer.items():
        for a, _ in _moves(state):
            if score > z[a]:
                z[a] = score
    return _finish(z, need, stress)


# 先按只见当拍递推达标概率和终局得分，再用两拍分组的均值增量校正。
# 插值最多多出 15 个因子，选足够大的权重保证总分不溢入达标次数。
_UNIT = 256 * 2500 ** 32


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
def _points(n, c):
    if n == 0:
        return 0
    moves = _moves(c)
    wait = _points(n-1, moves[0][1])
    unit = 2500 ** (n-1)
    curves = []
    for _, d in moves[1:]:
        offset = _points(n-1, d)
        curves.append(tuple(offset+x*unit for x in range(1,6)))
    return _avg(wait, curves)


@functools.lru_cache(None)
def _risk(n, c, need):
    if need <= 0 or need > 5*n:
        return (_UNIT * (need <= 0) + 76 - need) * 2500**n + _points(n,c)
    moves = _moves(c)
    wait = _risk(n-1, moves[0][1], need)
    curves = [tuple(_risk(n-1, d, need-x) for x in range(1,6))
              for _, d in moves[1:]]
    return _avg(wait, curves)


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
def _slots(n, c):
    if not n:
        return 0
    return max(bool(a) + _slots(n-1,d) for a,d in _moves(c))


@functools.lru_cache(None)
def _corrected(n, c, need):
    # 对目标作均值平移，余数部分插值。所有路径统一多乘 2500**n。
    den = 2500**n
    # 仅按冷却与剩余拍数判定不可能达标的分支，避免平移超出取值范围。
    if need > 5*_slots(n,c):
        return ((76-need)*den + _pair(n,c))*den
    diff = _pair(n,c) - _points(n,c)
    whole, part = divmod(diff, den)
    v = _risk(n,c,need-whole)
    if not part:
        return den*v
    return (den-part)*v + part*_risk(n,c,need-whole-1)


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
        values = tuple(max(_corrected(n, state, need-t) for state, need in paths)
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


def decide(rgb):
    n = 20 - rgb[240:300:3].count(250)
    if n <= 0:
        return 0, "二十拍已经结束。"
    need = 76 - rgb[300:600:3].count(97)
    stress = rgb[12] == 188
    cool = tuple(rgb[i:i+12:3].count(242) for i in range(0,240,60))
    if all(cool):
        return 0, "四机都在冷却，等待一拍。"
    frames = [(0,) + tuple(5 - rgb[i:i+15:3].count(16)
                            for i in range(offset, 240, 60))
              for offset in (15,30,45)[:n]]
    if stress and n == 20:
        # 奇数长度分组最终剩单拍，偶数分组的缓存也在首帧准备。
        _pair(14, cool)
    scores = frames[0]
    best = None
    scale = 2500**(n-3) if n in (4,5) else 1
    columns, means = {}, {}
    for a, d in _moves(cool):
        current = scores[a]
        if stress and n > 5:
            key = _pressure(d, frames[1:], n, need-current, columns, means), current, -a
        else:
            win, value = _option(d, frames[1:], n, need-current, stress, columns, means)
            key = win, round(value + current * scale, 9), current, -a
        if best is None or key > best:
            best = key
            action = a
    if not action:
        return 0, '本拍等待，保留后续高分曝光机会。'
    why = '优先提高达标机会' if stress or n <= 5 else '结合预告和冷却估算后续收益'
    return action, f'{why}，选{action}号机得{scores[action]}分。'
