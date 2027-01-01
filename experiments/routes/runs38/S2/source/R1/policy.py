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
    seen = {}
    best = [(-1,-1)] * 625
    for a, ca in _moves(c):
        table = [[-1000]*5 for _ in range(5)]
        for b, cb in _moves(ca):
            gain = y[a] + z[b]
            for k, ck in _moves(cb):
                for j, cj in _moves(ck):
                    value = gain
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
                val = _finish(offsets, need, stress)
                seen[offsets] = val
            if val > best[i]:
                best[i] = val
    wins = total = 0
    for (_, weight), (w, v) in zip(_draws(stress), best):
        wins += weight * w
        total += weight * v
    return wins, total


def _option(c, future, n, need, stress, columns, means):
    if n > 5:
        return _prob(c, future, n, need, stress, columns, means), 0
    if n == 5:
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


# 每个未见拍的总质量为 2500。高位储存达标质量，低位为超过目标的分差之和。
# 18 个未知拍内的最大分差总和小于该基数，所以比较顺序准确。
_UNIT = 1 << 220
_NONE = -_UNIT


def _mix(row, stress):
    # row 首项为等待，其余每 5 项对应一台相机分值 1..5 时的最优效用。
    # 从高往低合并边际阶梯，区分独立分值和共同分值。
    lower = max(row[0], row[1], row[6], row[11], row[16])
    events = []
    for start in (1, 6, 11, 16):
        for j in range(4, 0, -1):
            u = row[start+j]
            if u <= lower:
                break
            events.append((u, j+1))
    events.sort(reverse=True)
    miss, common = 625, 5
    coeff = 3 if stress else 4
    out = 0
    for u, k in events:
        take = miss // k
        miss -= take
        weight = coeff * take
        if stress and k <= common:
            weight += 125
            common -= 1
        out += u * weight
    return out + lower * (coeff * miss + (125 * common if stress else 0))


@functools.lru_cache(None)
def _tail(n, c, gap, stress):
    # 超出五拍的部分暂只观察当拍，按剩余目标递推最优达标概率。
    if n == 0:
        return (_UNIT if gap <= 0 else 0) - gap
    if gap < 0 or gap > 5*n+1:
        anchor = 0 if gap < 0 else 5*n+1
        return _tail(n, c, anchor, stress) + (anchor-gap) * 2500**n
    row = [_NONE] * 21
    for a, d in _moves(c):
        if a == 0:
            row[0] = _tail(n-1, d, gap, stress)
        else:
            for j in range(1, 6):
                row[5*a+j-5] = _tail(n-1, d, gap-j, stress)
    return _mix(row, stress)


def _grid(opts):
    # 三拍选择已归并成效用。以下枚举第四拍各机分值，取第四拍最优行动。
    w, a, b, c, d = opts
    return tuple(max(w, u, v, s, t)
                 for u in a for v in b for s in c for t in d)


def _prob(c, future, n, gap, stress, columns, means):
    y, z = future
    best = [_NONE] * 625
    empty = (_NONE,) * 5
    for a, ca in _moves(c):
        # 决定第二拍时只多看到第四拍。以第四、五拍动作和两拍分值之和
        # 为索引，最大化第三拍动作，取值时允许依赖两次揭示。
        tab = {}
        for b, cb in _moves(ca):
            rem = gap - y[a] - z[b]
            for k, ck in _moves(cb):
                for j, cj in _moves(ck):
                    row = tab.setdefault((k, j), [_NONE]*11)
                    nonzero = bool(k) + bool(j)
                    for x in range(nonzero, nonzero*5+1):
                        val = _tail(n-5, cj, rem-x, stress)
                        if val > row[x]:
                            row[x] = val
        mat = [[_NONE, empty, empty, empty, empty] for _ in range(21)]
        for (k, j), vals in tab.items():
            for v in range(1 if j else 0, 6 if j else 1):
                mat[5*j+v-5 if j else 0][k] = tuple(vals[v+1:v+6]) if k else vals[v]
        cols = []
        for opts in mat:
            key = tuple(opts)
            if key not in columns:
                columns[key] = _grid(opts)
            cols.append(columns[key])
        for i, row in enumerate(zip(*cols)):
            val = means.get(row)
            if val is None:
                val = means[row] = _mix(row, stress)
            if val > best[i]:
                best[i] = val
    return sum(w*x for (_,w), x in zip(_draws(stress), best))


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
    scores = frames[0]
    best = None
    scale = 2500**(n-3) if n in (4,5) else 1
    columns, means = {}, {}
    for a, d in _moves(cool):
        current = scores[a]
        win, value = _option(d, frames[1:], n, need-current, stress, columns, means)
        key = win, (value + current * scale if n <= 5 else 0), current, -a
        if best is None or key > best:
            best = key
            action = a
    if not action:
        return 0, '本拍等待，保留后续高分曝光机会。'
    why = '考虑预告与达标机会'
    return action, f'{why}，选{action}号机得{scores[action]}分。'
