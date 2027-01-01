import itertools
"""三拍预告、条件积分与信息收益估计。只缓存公开规则的递推值。"""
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


# 每个分数的计数占一段二进制位。最多有十五个未知尾拍。
# 多项式相乘等同于将两段独立得分按和归并。
_BITS = _UNIT[15].bit_length()
_RADIX = 1 << _BITS
_MASK = _RADIX - 1


@lru_cache(None)
def _second(stress, available):
    # 两拍中的后一拍只需最高和次高机。恰好占用最高机时取次高。
    weights = {}
    for sample in itertools.product(range(1,6), repeat=len(available)):
        order = sorted(zip(sample,available), key=lambda item: (-item[0],item[1]))
        hi = order[0] if order else (0,0)
        lo = order[1] if len(order)>1 else (0,0)
        weight = (3 if stress else 4)*5**(4-len(available))
        if stress and len(set(sample)) <= 1:
            weight += 625 if not sample else 125
        key = hi,lo
        weights[key] = weights.get(key,0)+weight
    return weights


@lru_cache(None)
def _blocks(stress, first, second):
    # 先合并后一拍同类分值，再按前一拍各相机的得分事件递增积分。
    weights = {}
    for (hi,lo),mass in _second(stress,second).items():
        events = []
        common = [(-1,)]*5
        counts = [0,5,5,5,5]
        for a in (0,)+first:
            val,b = lo if a==hi[1] and a else hi
            counts[a] = 0
            for x in (range(1,6) if a else (0,)):
                # 同分时优先两拍后剩余冷却之和较小，再优先短冷却的后一拍。
                event = x+val,-max(0,a-1)-b,-b,-a
                events.append(event)
                if not a:
                    common = [event]*5
                elif event>common[x-1]:
                    common[x-1] = event
        events.sort()
        prev = 0
        for score,_,neg_b,neg_a in events:
            counts[-neg_a] += 1
            total = counts[0]*counts[1]*counts[2]*counts[3]*counts[4]
            if total>prev:
                key = score,-neg_a,-neg_b
                weights[key] = weights.get(key,0)+mass*(3 if stress else 4)*(total-prev)
                prev=total
        if stress:
            for score,_,neg_b,neg_a in common:
                key = score,-neg_a,-neg_b
                weights[key] = weights.get(key,0)+mass*125
    return weights


@lru_cache(None)
def _kernel(stress, state):
    m1=dict(_moves(state))
    first=tuple(a for a in m1 if a)
    second=tuple(b for b,_ in _moves(m1[0]) if b)
    rows={}
    for (score,a,b),mass in _blocks(stress,first,second).items():
        after=dict(_moves(m1[a]))[b]
        if after not in rows:
            rows[after]=[0,0,0]
        row=rows[after]
        row[0]+=mass<<(_BITS*score)
        row[1]+=mass
        row[2]+=mass*score
    return tuple((after,*row) for after,row in rows.items())


@lru_cache(None)
def _distribution(stress, state, n):
    if n==0:
        return 1,0
    poly=mean=0
    if n==1:
        m=state.count(0)
        if not m:
            return 2500,0
        for x in range(1,6):
            mass=(x**m-(x-1)**m)*5**(4-m)*(3 if stress else 4)
            if stress:
                mass+=125
            poly+=mass<<(_BITS*x)
            mean+=x*mass
    else:
        for after,block,mass,points in _kernel(stress,state):
            future,expected=_distribution(stress,after,n-2)
            poly+=block*future
            mean+=expected*mass+points*_UNIT[n-2]
    return poly,mean


@lru_cache(None)
def _suffix(stress, state, n):
    poly,_=_distribution(stress,state,n)
    return poly*((1 << (_BITS*(5*n+1)))-1)//_MASK


@lru_cache(None)
def _raw_tail(stress, state, n, need):
    _,mean=_distribution(stress,state,n)
    if need is None or need>5*n:
        return 0,mean
    if need<=0:
        return _UNIT[n],mean
    cumulative = _suffix(stress,state,n)
    misses = (cumulative >> (_BITS*(need-1))) & _MASK
    return _UNIT[n]-misses,mean


@lru_cache(None)
def _gains(stress, n):
    # 将同起点的期望差作为信息收益的不确定区间。
    # 在整数收益点间线性插值并积分。省略同一 n 共用的归一化因子。
    if n <= 2:
        return (1,)
    start=(0,0,0,0)
    unit=_UNIT[n]
    maximum=n*_distribution(stress,start,1)[1]*_UNIT[n-1]
    spread=maximum-_distribution(stress,start,n)[1]
    if spread <= 0:
        return (1,)
    whole,part=divmod(spread,unit)
    weights=[0]*(whole+2)
    for k in range(whole):
        weights[k]+=unit*unit
        weights[k+1]+=unit*unit
    weights[whole]+=part*(2*unit-part)
    weights[whole+1]+=part*part
    return tuple(weights)


@lru_cache(None)
def _tail(stress, state, n, need):
    # 任务规定的硬上界不会因信息增益而改变。
    if need is None or need>5*n or n<=2:
        return _raw_tail(stress,state,n,need)
    weights=_gains(stress,n)
    mean=_distribution(stress,state,n)[1]
    value=sum(w*_raw_tail(stress,state,n,need-gain)[0] for gain,w in enumerate(weights))
    return value,mean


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
    # 余下的分布由两拍分块积分得到。
    threshold = need if 0 < need <= 5 * left else None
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
