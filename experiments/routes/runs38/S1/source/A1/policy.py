"""三拍预告与两层随机揭晓的条件规划。只缓存公开规则的递推值。"""
from functools import lru_cache

# 一拍共用分母 2500。独立四元组各重 4 或 3，
# 压力档另外五个全相同四元组各重 125。
_UNIT = tuple(2500 ** n for n in range(21))


@lru_cache(None)
def _moves(state):
    free = tuple(max(0, t - 1) for t in state)
    out = [(0, free)]
    for i, t in enumerate(state, 1):
        if not t:
            out.append((i, free[:i-1] + (i,) + free[i:]))
    return tuple(out)


def _expect(stress, rows):
    """已知各机五档收益和等待收益，求 E[max(过线概率, 平均分)]，按字典序选。"""
    wait = rows[0][0]
    events = []
    counts = [5] * 5
    common = [wait] * 5
    for i in range(1, 5):
        row = rows[i]
        if not row:
            continue
        counts[i] = 0
        for j, val in enumerate(row):
            if val < wait:
                val = wait
            events.append((val, i))
            if stress and val > common[j]:
                common[j] = val
    if not events:
        return wait[0] * 2500, wait[1] * 2500
    # 独立抽取时最大值的累积分布是边缘累积分布之积。
    p = e = previous = 0
    weight = 3 if stress else 4
    events.sort()
    for (success, value), i in events:
        counts[i] += 1
        total = counts[1] * counts[2] * counts[3] * counts[4]
        if total > previous:
            mass = weight * (total - previous)
            p += mass * success
            e += mass * value
            previous = total
    if stress:
        for success, value in common:
            p += 125 * success
            e += 125 * value
    return p, e


@lru_cache(None)
def _tail(stress, state, n, need):
    """窗外近似为只能看当拍的最优决策。need=None 表示按期望分规划。"""
    if n == 0:
        return int(need is not None and need <= 0), 0
    if need is not None and (need <= 0 or need > 5 * n):
        return (_UNIT[n] if need <= 0 else 0), _tail(stress, state, n, None)[1]
    rows = [None] * 5
    for action, after in _moves(state):
        row = []
        if need is None:
            _, value = _tail(stress, after, n - 1, None)
            for r in (range(1, 6) if action else (0,)):
                row.append((0, value + r * _UNIT[n-1]))
        else:
            for r in (range(1, 6) if action else (0,)):
                p, value = _tail(stress, after, n - 1, need - r)
                row.append((p, value + r * _UNIT[n-1]))
        rows[action] = row
    return _expect(stress, rows)


def _known(state, values):
    if not values:
        return 0
    return max(values[0][a] + _known(next_state, values[1:])
               for a, next_state in _moves(state))


def _forecast(stress, after_a, values, first, n, need):
    # 选第一拍后即可看到第四拍。联合选择二、三、四拍，
    # 同一第四拍相机和分值下，先取所有中间路径的最优值。
    second, third = values[1], values[2]
    rows = [None] * 5
    unit = _UNIT[n]
    for b, after_b in _moves(after_a):
        for c, after_c in _moves(after_b):
            known = first + second[b] + third[c]
            for d, after_d in _moves(after_c):
                row = rows[d]
                if not row:
                    row = [(-1, 0)] * (5 if d else 1)
                    rows[d] = row
                if need is None:
                    _, future = _tail(stress, after_d, n, None)
                    base = known * unit + future
                    if base + (unit if d else 0) > row[0][1]:
                        rows[d] = [(0, base + r * unit)
                                   for r in (range(1, 6) if d else (0,))]
                else:
                    for j, r in enumerate(range(1, 6) if d else (0,)):
                        score = known + r
                        p, v = _tail(stress, after_d, n, need - score)
                        pair = (p, score * unit + v)
                        if pair > row[j]:
                            row[j] = pair
    return _expect(stress, rows)



# 第四拍的四机值向量按 5 进制顺序排列。
# 第四、第五拍各自都有共用分与独立分两种情况。
def _lift(stress, row):
    # row 是每个第五拍动作、分值对应的最好路径价值
    wait = row[0]
    events = []
    counts = [5] * 5
    common = [wait]*5
    for i in (1,2,3,4):
        vals = row[5*i-4:5*i+1]
        if vals[-1] <= wait:
            continue
        counts[i] = 0
        for j,val in enumerate(vals):
            if val < wait:
                val = wait
            events.append((val,i))
            if stress and val > common[j]:
                common[j] = val
    if not events:
        return wait*2500
    events.sort()
    previous = value = 0
    for val,i in events:
        counts[i] += 1
        total = counts[1]*counts[2]*counts[3]*counts[4]
        value += (total-previous)*val
        previous = total
    return value*3+sum(common)*125 if stress else value*4


def _plan(stress, state, values, n, need):
    first, second, third = values
    # 胜算计数的最小差是 1，乘足够大的整数即可优先于所有得分差。
    unit = _UNIT[n]
    factor = 128*_UNIT[n+2]
    @lru_cache(None)
    def integrate(row):
        if need is None:
            row = (row[0],) + tuple(x+r*unit for x in row[1:] for r in range(1,6))
        return _lift(stress, row)

    @lru_cache(None)
    def plan_after_two(after_b, given):
        # 表的一个格子为固定第四拍动作 d 与得分 r、第五拍动作 e
        # 与得分 v 时，最好的第三拍选择。只求期望时 v 可最后补加。
        size = 21 if need is not None else 5
        empty = -16*unit
        table = [[[empty]*size for r in range(5)] for d in range(5)]
        for c,sc in _moves(after_b):
            subtotal = given + third[c]
            for d,sd in _moves(sc):
                for e,se in _moves(sd):
                    if need is None:
                        base = subtotal*unit + _tail(stress,se,n,None)[1]
                        for r in (range(1,6) if d else (0,)):
                            row = table[d][r-1]
                            value = base+r*unit
                            if value > row[e]:
                                row[e] = value
                    else:
                        for r in (range(1,6) if d else (0,)):
                            row = table[d][r-1]
                            for v in (range(1,6) if e else (0,)):
                                j = 5*e-5+v if e else 0
                                score = subtotal+r+v
                                p,y = _tail(stress,se,n,need-score)
                                value = p*factor + score*unit + y
                                if value > row[j]:
                                    row[j] = value
        # 按第四拍分值依次更新各第五拍候选的价值。相同向量归并。
        wait = tuple(table[0][-1])
        keys = [0]
        rows = [wait]
        for alternatives in table[1:]:
            if alternatives[-1][0] == empty:
                keys = [k for k in keys for _ in range(5)]
                continue
            merged = {}
            index = []
            for base in rows:
                for alt in alternatives:
                    row = tuple(a if a>b else b for a,b in zip(base,alt))
                    index.append(merged.setdefault(row,len(merged)))
            keys = [index[j] for k in keys for j in range(5*k,5*k+5)]
            rows = merged
        scores = [integrate(row) for row in rows]
        return [scores[k] for k in keys]

    best = None
    for a,sa in _moves(state):
        possible = [(sb,first[a]+second[b]) for b,sb in _moves(sa)]
        candidates = []
        for sb,given in possible:
            if any(g >= given and other != sb and all(x<=y for x,y in zip(other,sb))
                   for other,g in possible):
                continue
            candidates.append(plan_after_two(sb,given))
        # 第二拍知道第四拍，还不能看第五拍。
        row = list(map(max,zip(*candidates))) if len(candidates)>1 else candidates[0]
        total = 3*sum(row)+125*sum(row[::156]) if stress else 4*sum(row)
        key = (total,first[a],-a)
        if best is None or key > best:
            best = key
            action = a
    integrate.cache_clear()
    plan_after_two.cache_clear()
    return action


def decide(rgb):
    state = tuple(rgb[i:i+12].count(b'\xf2\x5f\x5c') for i in range(0, 240, 60))
    stress = rgb[12] == 188
    left = 20 - rgb[240:300].count(b'\xfa\xfa\xfa')
    need = 76 - rgb[300:].count(b'\x61\xd9\x95')
    if left <= 0:
        return 0, "观测已结束。"
    if all(state):
        return 0, "四机冷却，等待一拍。"
    values = []
    for x, color in ((15, b'\xff\xd1\x66'), (30, b'\x3e\xd9\xd0'), (45, b'\x60\x9a\xf8'))[:left]:
        values.append([0] + [rgb[i+x:i+x+15].count(color) for i in range(0, 240, 60)])
    # 看不见的拍数不多于最长冷却加一时做过线概率递推，
    # 更远期用期望分，避免把长期缺少预告的低胜算误当真实胜算。
    threshold = need if 0 < need <= 5 * left and left <= 8 else None
    if left >= 5:
        action = _plan(stress, state, values, left-5, threshold)
    else:
        best = None
        for a, after_a in _moves(state):
            first = values[0][a]
            if left <= 3:
                result = (0, first + _known(after_a, values[1:]))
            else:
                result = _forecast(stress, after_a, values, first, left - 4, threshold)
            key = (result, first, -a)
            if best is None or key > best:
                best = key
                action = a
    if action == 0:
        return 0, "等待一拍，保留相机给后续更高分。"
    aim = "可见尾局总分" if left <= 3 else ("预计过线概率" if threshold is not None else "预计总分")
    return action, f"选{action}号机得{values[0][action]}分，结合预告和冷却优先考虑{aim}。"
