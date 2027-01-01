"""三拍预告和后续条件规划。只缓存公开规则的递推值。"""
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


# 第四拍四元组的顺序按相机 1 到 4 作字典序排列。
def _options(stress, state, third, prefix, n, need, unit):
    # d 为第四拍动作，x 为所得分；列表中每列分别表示某个
    # 第五拍动作、分值。按该列择优选取第三拍动作 c。
    groups = [[] for _ in range(5)]
    for c, after_c in _moves(state):
        k = prefix + third[c]
        for d, after_d in _moves(after_c):
            for e, after_e in _moves(after_d):
                groups[d].append((k, e, after_e))
    width = 5 if need is None else 21
    current = [(-1,) * width]
    for d, paths in enumerate(groups):
        if not paths:
            current = [a for a in current for _ in range(5)]
            continue
        if need is None:
            base = [-1] * width
            for k, e, state in paths:
                score = k * unit + _tail(stress, state, n, None)[1]
                if score > base[e]:
                    base[e] = score
            rows = [tuple(v + x*unit if v >= 0 else v for v in base)
                    for x in (range(1,6) if d else (0,))]
        else:
            rows = []
            for x in (range(1,6) if d else (0,)):
                base = [-1] * width
                for k, e, state in paths:
                    for y in (range(1,6) if e else (0,)):
                        q = k + x + y
                        p, v = _tail(stress, state, n, need-q)
                        value = p * (128 * _UNIT[n+2]) + v + q * unit
                        j = (e-1)*5+y if e else 0
                        if value > base[j]:
                            base[j] = value
                rows.append(tuple(base))
        if d == 0:
            current = rows
        else:
            current = [tuple(map(max, a, b)) for a in current for b in rows]
    return current


def _fifth(stress, vals, need, unit):
    # 等待可行；第五拍四机各有五档，期望分分支只需存每机的截距。
    wait = vals[0]
    events = []
    common = [wait]*5
    counts = [0]*4
    for i in range(4):
        if need is None:
            gain = vals[i+1]
            if gain < 0 or gain + 5*unit <= wait:
                counts[i] = 5
                continue
            row = (gain+y*unit for y in range(1,6))
        else:
            row = vals[i*5+1:i*5+6]
        for j, v in enumerate(row):
            if v <= wait:
                counts[i] += 1
                continue
            events.append((v,i))
            if stress and v > common[j]:
                common[j] = v
    events.sort()
    # 从最低值向上积分尾概率
    last = wait
    result = wait * 625
    for v,i in events:
        if v > last:
            result += (v-last)*(625-counts[0]*counts[1]*counts[2]*counts[3])
            last = v
        counts[i] += 1
    return 3*result+125*sum(common) if stress else 4*result


def _two_draws(stress, after_a, values, first, n, need, cache, mem):
    unit = _UNIT[n]
    best = []
    for b, after_b in _moves(after_a):
        prefix = first + values[1][b]
        key = (after_b, prefix if need is not None else None)
        if key not in mem:
            opts = _options(stress,after_b,values[2],prefix if need is not None else 0,n,need,unit)
            combined = []
            for v in opts:
                score = cache.get(v)
                if score is None:
                    score = cache[v] = _fifth(stress,v,need,unit)
                combined.append(score)
            mem[key] = combined
        candidates = mem[key]
        if need is None:
            offset = prefix*2500*unit
            candidates = [v+offset for v in candidates]
        best = list(map(max,best,candidates)) if best else candidates
    result = sum(best)
    if stress:
        result = 3*result+125*sum(best[::156])
    else:
        result *= 4
    return result


# 两两独立的 25 个四元组和 5 个共用分四元组。通过不同的
# 平移量（按列固定）避免每个正交表都重复恰好同一组同分项。
def _quadrature(q):
    return [(0,i+1,j+1,1+(i+j+q)%5,1+(i+2*j+2*q+1)%5)
            for i in range(5) for j in range(5)] + [(0,t,t,t,t) for t in range(1,6)]


# 以 Z、Y、X 为外到内的顺序拼接各情景。高位为比较保护位。
@lru_cache(None)
def _pack():
    x,y,z = [],[],[]
    for axis, target in enumerate((x,y,z)):
        rows = _quadrature(axis)
        for a in range(5):
            vals = [r[a]*32 for r in rows]
            block = 30 if axis==2 else 1
            times = 900 if axis==0 else 30 if axis==1 else 1
            target.append(int.from_bytes(b''.join(v.to_bytes(4,'little')*block
                                              for v in vals)*times,'little'))
    one = int.from_bytes(b'\1\0\0\0'*900,'little')
    return x,y,z,one,int.from_bytes(b'\0\0\0\x80'*27000,'little')


def _vmax(a,b,guard):
    m = (a+guard-b)&guard
    return b ^ ((a^b)&(m-(m>>31)))


def _sum_axis(v, width, stress):
    # 求和各独立情景和共用情景，公分母 100。
    mask = (1<<width)-1
    indep = v & ((1<<(25*width))-1)
    common = v >> (25*width)
    def fold(a, n):
        while n>1:
            n = (n+1)//2
            a = (a >> (n*width)) + (a & ((1<<(n*width))-1))
        return a & mask
    if stress:
        return 3*fold(indep,25) + 5*fold(common,5)
    return 4*fold(indep,25)


def _six(stress, state, values, n):
    x,y,z,short,guard = _pack()
    @lru_cache(None)
    def end(s):
        best=0
        for f,t in _moves(s):
            ev = _tail(stress,t,n,None)[1]
            offset = (32*ev+_UNIT[n]//2)//_UNIT[n]
            best = _vmax(best,z[f]+short*offset,short<<31)
        return best

    @lru_cache(None)
    def penultimate(s):
        best=0
        for e,t in _moves(s):
            best = _vmax(best,y[e]+end(t),short<<31)
        raw = best.to_bytes(3600,'little')
        return int.from_bytes(b''.join(raw[i:i+4]*30 for i in range(0,3600,4)),'little')

    @lru_cache(None)
    def fourth(s):
        best=0
        for d,t in _moves(s):
            best = _vmax(best,x[d]+penultimate(t),guard)
        return _sum_axis(best,900*32,stress)

    @lru_cache(None)
    def third(s):
        best=0
        for c,t in _moves(s):
            best = _vmax(best,short*values[2][c]*3200+fourth(t),short<<31)
        return _sum_axis(best,30*32,stress)
    scores={}
    small=short&((1<<960)-1)
    for a,s in _moves(state):
        best=0
        for b,t in _moves(s):
            best = _vmax(best,small*values[1][b]*320000+third(t),small<<31)
        scores[a]=values[0][a]*32000000+_sum_axis(best,32,stress)
    end.cache_clear()
    penultimate.cache_clear()
    fourth.cache_clear()
    third.cache_clear()
    return scores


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
    # 剩六拍内直接算过线概率，最多把窗外最后一拍当作只见当拍，
    # 更远期用期望分，避免把长期缺少预告的低胜算误当真实胜算。
    threshold = need if 0 < need <= 5 * left and left <= 6 else None
    six = _six(stress,state,values,left-6) if left > 6 else None
    best = None
    cache, mem = {}, {}
    for a, after_a in _moves(state):
        first = values[0][a]
        if left <= 3:
            result = (0, first + _known(after_a, values[1:]))
        elif six:
            result = six[a]
        elif left > 4:
            result = _two_draws(stress,after_a,values,first,left-5,threshold,cache,mem)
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
