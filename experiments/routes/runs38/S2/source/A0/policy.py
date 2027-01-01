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
        key = win, round(value + current * scale, 9), current, -a
        if best is None or key > best:
            best = key
            action = a
    if not action:
        return 0, '本拍等待，保留后续高分曝光机会。'
    why = '末段优先提高达标机会' if n <= 5 else '结合预告和冷却估算后续收益'
    return action, f'{why}，选{action}号机得{scores[action]}分。'
