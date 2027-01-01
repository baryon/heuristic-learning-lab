"""云隙测星。前三拍已知，随后两拍按实际揭晓顺序积分。"""
from functools import lru_cache
from itertools import product


# 每拍使用 2500 个等权份额。整数递推可精确处理概率相等的情况。
DEN = 2500
# 最后五拍，胜率优先于期望分。两次积分后总分的分子至多 25*DEN**2。
BONUS = 26 * DEN ** 2


def transitions():
    start = (0, 0, 0, 0)
    pending = [start]
    graph = {}
    for state in pending:
        base = tuple(max(0, t - 1) for t in state)
        moves = [(0, base)]
        for i, t in enumerate(state):
            if t == 0:
                moves.append((i + 1, base[:i] + (i + 1,) + base[i + 1:]))
        graph[state] = tuple(moves)
        for a, child in moves:
            if child not in pending:
                pending.append(child)
    return graph


NEXT = transitions()


def average(row, unit, stress, goal=None):
    """候选收益为 row[0] 或 row[i]+unit*随机分(i)，求最大值的加权和。

    独立部分由各自不超过某值的份数连乘得到最大值分布；
    共用部分只需考虑最大偏移。返回分子，分母额外乘 DEN。
    """
    wait = row[0]
    high = max(row[1:])
    if high < 0 or wait >= high + 5 * unit:
        return DEN * (wait + (BONUS if goal is not None and wait >= goal else 0))
    events = []
    counts = [5, 5, 5, 5, 5]
    for i in range(1, 5):
        offset = row[i]
        if offset >= 0 and offset + 5 * unit > wait:
            counts[i] = 0
            for k in range(1, 6):
                events.append((max(wait, offset + unit * k), i))
    events.sort()
    value = previous = 0
    for points, i in events:
        counts[i] += 1
        total = counts[1] * counts[2] * counts[3] * counts[4]
        if total > previous:
            value += (total - previous) * (points + (BONUS if goal is not None and points >= goal else 0))
            previous = total
    if not stress:
        return 4 * value
    common = 0
    for k in range(1, 6):
        points = max(wait, high + k * unit)
        common += points + (BONUS if goal is not None and points >= goal else 0)
    return 3 * value + 125 * common


@lru_cache(maxsize=2)
def tails(stress):
    """更远的尾段近似为只见本拍，每次选择立即分与剩余期望之和最高的动作。"""
    values = {state: 0 for state in NEXT}
    unit = 1
    result = [(unit, values)]
    for _ in range(15):
        layer = {}
        for state, actions in NEXT.items():
            offsets = [-1] * 5
            for a, child in actions:
                offsets[a] = values[child]
            layer[state] = average(offsets, unit, stress)
        unit *= DEN
        values = layer
        result.append((unit, values))
    return result


@lru_cache(maxsize=16)
def projection(active):
    """625 个第四拍向量投影到可选相机，便于不同第二拍方案按观察值对齐。"""
    indexes = []
    for digits in product(range(5), repeat=4):
        code = 0
        for d in active:
            code = 5 * code + digits[d - 1]
        indexes.append(code)
    return indexes


def reveal(matrix, unit, stress, goal, cache):
    """给定前两动作，依次枚举第四拍分值，再对第五拍求期望。

    matrix[d][e] 已在固定第四、五动作时最大化第三拍的收益。每个第四拍
    向量下，按列对 d 取最大，保留各 e 对应的偏移供第五拍揭晓后选择。
    """
    profiles = [tuple(matrix[0])]
    active = []
    for d in range(1, 5):
        row = matrix[d]
        if row[0] < 0:
            continue
        active.append(d)
        shifts = [tuple(x + unit*k if x >= 0 else -1 for x in row) for k in range(1, 6)]
        profiles = [tuple(map(max, base, shifted)) for base in profiles for shifted in shifts]
    utilities = []
    for profile in profiles:
        value = cache.get(profile)
        if value is None:
            value = average(profile, unit, stress, goal)
            cache[profile] = value
        utilities.append(value)
    return map(utilities.__getitem__, projection(tuple(active)))


def evaluate(s1, first_points, second, third, remaining, stress, goal, unit, tail, cache):
    """固定第一拍，第二拍能见第四拍，不能见第五拍。"""
    options = []
    for b, s2 in NEXT[s1]:
        matrix = [[-1] * 5 for _ in range(5)]
        for c, s3 in NEXT[s2]:
            points = (first_points + second[b] + third[c]) * unit
            for d, s4 in NEXT[s3]:
                row = matrix[d]
                if remaining == 4:
                    row[0] = max(row[0], points)
                else:
                    for e, s5 in NEXT[s4]:
                        row[e] = max(row[e], points + tail[s5])
        options.append(reveal(matrix, unit, stress, goal, cache))
    # 同一第四拍向量下，选对第五拍求期望后最优的第二拍方案。
    best = list(map(max, *options)) if len(options) > 1 else list(options[0])
    if stress:
        return 3 * sum(best) + 125 * sum(best[::156])
    return 4 * sum(best)


def exact(state, visible):
    if not visible:
        return 0
    return max(visible[0][a] + exact(child, visible[1:]) for a, child in NEXT[state])


"""估计第四拍起继续接收预告的增益。在两种信息结构下使用相同的积分网格。"""

# 32 个槽。前五个共用，之后是 25 个两两独立的正交表点，最后两个留空。
# 16 位无符号小格并行计算。1 分用 Q 个单位，最高位留给逐格比较。
Q = 32
N = 32
WORD = 16
DEPTH = 17


def units(n):
    return ((1 << (WORD*n))-1)//65535


ONE = units(N)
SQUARE = units(N*N)
CUBE = units(N*N*N)
G2, G3 = SQUARE << 15, CUBE << 15
COPIES = CUBE // SQUARE
EXPAND = SQUARE // ONE
COMMON = units(5)*65535
NORMAL = (units(25)*65535) << (5*WORD)
SMALL = (1 << WORD)-1


def larger(a,b,guard):
    """高位借位比较，每格选择较大的非负数。"""
    choose = ((a|guard)-b)&guard
    mask = choose - (choose >> 15)
    return b^((a^b)&mask)


@lru_cache(maxsize=32)
def quadrature(h,reverse=False):
    # 模五运算使任意两列都遍历 25 种组合。随余长轮换相机，分散高阶误差。
    rows = [(v,)*4 for v in range(5)]
    for i in range(5):
        for j in range(5):
            y = (i,j,(i+j+h)%5,(i+2*j+2*h)%5)
            if reverse:
                y = tuple(4-t for t in y)
            r = h%4
            rows.append(y[r:]+y[:r])
    rows += [(0,)*4]*2
    return (0,)+tuple(sum((u+1)*Q << (WORD*k) for k,u in enumerate(col)) for col in zip(*rows))


def high_axis(h,n,reverse):
    # v[x] 变为 v[x,y] 或 v[x,y,z]；其余变量在低位。
    repeat = ONE if n == N else SQUARE
    return tuple(sum(((v >> (WORD*i)) & SMALL) << (WORD*i*n) for i in range(N))*repeat
                 for v in quadrature(h,reverse))


@lru_cache(maxsize=4)
def masks(stress,n):
    repeat = CUBE//ONE if n == N*N else EXPAND
    return NORMAL*repeat,COMMON*repeat if stress else 0


def integrate(v,stress,n):
    # 每 32 格一组，按末维求加权和，分母 100。填充槽权重为零。
    # 两档、两方向的完整递推见 verify.py，每格加权和小于 65536。
    normal,shared = masks(stress,n)
    if stress:
        v = (v&normal)*3 + (v&shared)*5
    else:
        v = (v&normal)<<2
    v += v>>16
    v += v>>32
    v += v>>64
    v += v>>128
    v += v>>256
    return memoryview(v.to_bytes(2*N*n+2,'little')).cast('H')[:-1:N].tobytes()


# 四舍五入到最接近 Q 的分数刻度。用 2**26/100 的上取整值，
# 对 [0,65535] 的加权和，最大过量小于 0.01，不会跨下一个整数。
DUPLEX = units(3*N*N)//units(3)


def scale_down(blob):
    spaced = bytearray(6*N*N)
    spaced[::6] = blob[::2]
    spaced[1::6] = blob[1::2]
    value = ((int.from_bytes(spaced,'little') + DUPLEX*50)*671089) >> 26
    keep = memoryview(value.to_bytes(6*N*N,'little')).cast('H')[::3]
    return int.from_bytes(keep.tobytes(),'little')


def pair_values(h,unit,tail,reverse=False):
    """只知道两拍时的最优值，之后接父版尾值。"""
    minimum = min(tail.values())
    future = {s: ((v-minimum)*Q+unit//2)//unit for s,v in tail.items()}
    x = high_axis(h,N,reverse)
    y = quadrature(h-1,reverse)
    part = {}
    for s,actions in NEXT.items():
        best = future[actions[0][1]]*ONE
        for a,t in actions[1:]:
            best = larger(best,y[a]+future[t]*ONE,ONE << 15)
        part[s] = best*EXPAND
    result = {}
    for s,actions in NEXT.items():
        best = part[actions[0][1]]
        for a,t in actions[1:]:
            best = larger(best,x[a]+part[t],G2)
        result[s] = best
    return result


@lru_cache(maxsize=2)
def forecast(stress,reverse=False):
    """当前 X 和下拍 Y 已知，下下拍 Z 尚未揭晓时的期望最优值。
    F(s,X,Y) = E_Z max_a [ X[a] + F'(s_a,Y,Z) ]。
    """
    tail = tails(stress)
    values = [None,None,pair_values(2,*tail[0],reverse)]
    for h in range(3,DEPTH+1):
        previous = values[-1]
        # 各格对已知分数单调。首个格对应已知分数全为 1。
        low = min(q & SMALL for q in previous.values())
        lifted = {s:(v-SQUARE*low)*COPIES for s,v in previous.items()}
        x = high_axis(h,N*N,reverse)
        current = {}
        for s,actions in NEXT.items():
            best = lifted[actions[0][1]]
            for a,t in actions[1:]:
                best = larger(best,x[a]+lifted[t],G3)
            current[s] = scale_down(integrate(best,stress,N*N))
        values.append(current)
    return values


def reduced_scores(state,visible,profiles,stress):
    """以压缩积分点按先第三、再第二、最后第一动作的次序回推。"""
    current,second,third = visible
    cache = {}
    scores = {}
    for a,s1 in NEXT[state]:
        best = None
        for b,s2 in NEXT[s1]:
            f = cache.get(s2)
            if f is None:
                best_c = profiles[NEXT[s2][0][1]]
                for c,s3 in NEXT[s2][1:]:
                    best_c = larger(best_c,profiles[s3]+third[c]*Q*SQUARE,G2)
                f = tuple(memoryview(integrate(best_c,stress,N)).cast('H'))
                cache[s2] = f
            base = second[b]*Q*100
            row = [v+base for v in f]
            best = row if best is None else list(map(max,best,row))
        total = (5*sum(best[:5])+3*sum(best[5:30])) if stress else 4*sum(best[5:30])
        scores[a] = total+current[a]*Q*10000
    return scores


def adjustment(state,visible,remaining,stress):
    # 将独立分支与逐列反向的同一正交表配对，减小高阶联合分布的近似误差。
    h = min(remaining-3,DEPTH)
    delta = {a:0 for a,s1 in NEXT[state]}
    for reverse in (False,True):
        full = forecast(stress,reverse)[h]
        blind = pair_values(h,*tails(stress)[h-2],reverse)
        actual = reduced_scores(state,visible,full,stress)
        limited = reduced_scores(state,visible,blind,stress)
        for a in delta:
            delta[a] += actual[a]-limited[a]
    return delta


def choose(state, visible, remaining, stress, deficit):
    current = visible[0]
    if remaining <= 3:
        return max(NEXT[state], key=lambda pair:
                   current[pair[0]] + exact(pair[1], visible[1:remaining]))[0]
    goal = deficit if remaining <= 5 else None
    unit, tail = tails(stress)[max(remaining - 5, 0)]
    cache = {}
    correction = adjustment(state,visible,remaining,stress) if remaining>5 else None
    best_value = None
    best_action = 0
    for a, s1 in NEXT[state]:
        value = evaluate(s1, current[a], visible[1], visible[2], remaining,
                         stress, goal, unit, tail, cache)
        if correction:
            value = value*Q*20000 + correction[a]*unit*DEN**2
        if best_value is None or value > best_value:
            best_value, best_action = value, a
    return best_action


def decide(rgb):
    state = tuple(rgb[i:i+12].count(b"\xf2\x5f\x5c") for i in range(0, 240, 60))
    visible = [(0,) + tuple(rgb[i+offset:i+offset+15].count(color) for i in range(0, 240, 60))
               for offset, color in ((15, b"\xff\xd1\x66"), (30, b"\x3e\xd9\xd0"), (45, b"\x60\x9a\xf8"))]
    remaining = 20 - rgb[240:300].count(b"\xfa\xfa\xfa")
    stress = rgb[12] == 188
    deficit = 76 - rgb[300:].count(b"\x61\xd9\x95")
    if remaining == 0:
        return 0, "观测结束。"
    if len(NEXT[state]) == 1:
        return 0, "四机都在冷却，等待一拍。"
    action = choose(state, visible, remaining, stress, deficit)
    if remaining <= 3:
        aim = "余下分值全可见，取总分最高的安排"
    elif remaining <= 5:
        aim = "按未知分布优先争取达标，同概率再比均分"
    else:
        aim = "比较期望总分，估算后续预告带来的调度收益"
    if action == 0:
        return 0, aim + "，本拍留机等待。"
    return action, f"{aim}，选{action}号机得{visible[0][action]}分。"
