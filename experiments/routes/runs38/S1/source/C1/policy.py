"""在五拍以后的保守信息模型下，按全局达标概率、期望分依次选动作。"""
from functools import lru_cache
from itertools import product

DEN = 2500
# 余下最多十七个随机拍，概率最小非零差至少 DEN**-17。
BONUS = 101 * DEN ** 17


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



def average(row, stress):
    """每个相机有五个按观测分排序的效用，未就绪时填 -1。
    独立分支按事件扫过最大效用分布，共用分支按相同分数取最大。
    """
    wait = row[0]
    events = []
    counts = [5,5,5,5]
    for i in range(4):
        j = 5*i+1
        if row[j+4] > wait:
            counts[i] = 0
            events.extend((q,i) for q in row[j:j+5])
    if not events:
        return DEN*wait
    events.sort()
    previous = value = 0
    for q,i in events:
        counts[i] += 1
        total = counts[0]*counts[1]*counts[2]*counts[3]
        if total > previous:
            value += (total-previous)*max(wait,q)
            previous = total
    if not stress:
        return 4*value
    common = sum(max(wait,row[i],row[i+5],row[i+10],row[i+15]) for i in range(1,6))
    return 3*value + 125*common


@lru_cache(maxsize=2)
def tails(stress):
    """远端每拍仅知本拍分值。表按冷却与分数缺口索引，负缺口和不可能缺口合并。"""
    values = {s: (BONUS,0) for s in NEXT}
    unit = 1
    layers = [(unit, values)]
    for n in range(1,16):
        layer = {}
        # 已过 20-n 拍，最多得 5*(20-n) 分，较小缺口不会被访问。
        floor = max(0,76-5*(20-n))
        cap = 5*n+1
        # 缓存所有选择在同一后继的五个收益档。
        choices = {}
        for s,table in values.items():
            m = len(table)-1
            choices[s] = [tuple(table[min(m,max(0,g-k))]+unit*k for k in range(1,6))
                          for g in range(floor,cap+1)]
        blank = [(-1,)*5]*(cap+1)
        for s,actions in NEXT.items():
            wait = values[actions[0][1]]
            rows = [blank]*4
            for a,t in actions[1:]:
                rows[a-1] = choices[t]
            layer[s] = [None]*floor+[average((q,)+a+b+c+d,stress)
                        for q,a,b,c,d in zip((tuple(wait)+(wait[-1],)*5)[floor:],*rows)]
        unit *= DEN
        values = layer
        layers.append((unit,values))
    return layers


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



def reveal(matrix,stress,cache):
    """每个格子的效用向量由第四、五拍分值之和索引。
    第四拍分值给定后，保留第五拍每个动作及每个分数的最好效用。
    """
    active = []
    profiles = []
    for d,(a,b,c,e,f) in enumerate(matrix):
        if a[0] < 0:
            continue
        if not d:
            profiles = [(a[0],)+b[1:6]+c[1:6]+e[1:6]+f[1:6]]
        else:
            active.append(d)
            candidates = [(a[k],)+b[k+1:k+6]+c[k+1:k+6]+e[k+1:k+6]+f[k+1:k+6]
                          for k in range(1,6)]
            profiles = [tuple(map(max,old,new)) for old in profiles for new in candidates]
    utilities = []
    for profile in profiles:
        value = cache.get(profile)
        if value is None:
            value = average(profile, stress)
            cache[profile] = value
        utilities.append(value)
    return map(utilities.__getitem__, projection(tuple(active)))


def evaluate(s1, first_points, second, third, remaining, stress, deficit, unit, tail, cache, lookup):
    """第二拍见第四拍，第三拍见第五拍，五拍后按只见本拍近似。"""
    options = []
    empty = (-1,)*11
    for b,s2 in NEXT[s1]:
        matrix = [[empty]*5 for _ in range(5)]
        for c,s3 in NEXT[s2]:
            p = first_points + second[b] + third[c]
            for d,s4 in NEXT[s3]:
                row = matrix[d]
                for e,s5 in (NEXT[s4] if remaining >= 5 else ((0,s4),)):
                    key = (p,s5)
                    profile = lookup.get(key)
                    if profile is None:
                        t = tail[s5]
                        cap = len(t)-1
                        profile = tuple(t[min(cap,max(0,deficit-q))]+q*unit for q in range(p,p+11))
                        lookup[key] = profile
                    if row[e] is empty:
                        row[e] = profile
                    else:
                        row[e] = tuple(map(max,row[e],profile))
        options.append(reveal(matrix,stress,cache))
    best = list(map(max,*options)) if len(options)>1 else list(options[0])
    if stress:
        return 3*sum(best)+125*sum(best[::156])
    return 4*sum(best)


def exact(state, visible):
    if not visible:
        return 0
    return max(visible[0][a] + exact(child, visible[1:]) for a, child in NEXT[state])


def choose(state, visible, remaining, stress, deficit):
    current = visible[0]
    if remaining <= 3:
        return max(NEXT[state], key=lambda pair:
                   current[pair[0]] + exact(pair[1], visible[1:remaining]))[0]
    lookup = {}
    unit, tail = tails(stress)[max(remaining - 5, 0)]
    cache = {}
    best_value = -1
    best_action = 0
    for a, s1 in NEXT[state]:
        value = evaluate(s1, current[a], visible[1], visible[2], remaining,
                         stress, deficit, unit, tail, cache, lookup)
        if value > best_value:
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
    else:
        aim = "依次比较预计达标概率与期望分"
    if action == 0:
        return 0, aim + "，本拍留机等待。"
    return action, f"{aim}，选{action}号机得{visible[0][action]}分。"
