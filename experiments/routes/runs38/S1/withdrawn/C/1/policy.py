"""云隙测星。概率优先，积分到第五拍，余下按只见当拍递推。"""
from functools import lru_cache
from itertools import product

DEN = 2500
# 每个未知拍用 2500 个等权份额。即使仅多胜一个最小概率分支，也先取胜。
BONUS = 101 * DEN**20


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


def average(wait, rows, stress):
    """各相机的五个收益有序。合并独立抽样时的最大值分布，再加共用项。"""
    if not rows:
        return DEN * wait
    low = max(wait, max(row[0] for row in rows))
    active = [row for row in rows if row[4] > low]
    if not active:
        return DEN * low
    if len(active) == 1:
        return 500 * sum(max(low, x) for x in active[0])
    counts = [5] * 4
    events = []
    for i, row in enumerate(active):
        counts[i] = 0
        events.extend((max(x, low), i) for x in row)
    events.sort()
    value = previous = 0
    for x, i in events:
        counts[i] += 1
        total = counts[0] * counts[1] * counts[2] * counts[3]
        value += (total - previous) * x
        previous = total
    if not stress:
        return 4 * value
    common = sum(max(low, max(col)) for col in zip(*active))
    return 3 * value + 125 * common


@lru_cache(maxsize=2)
def tails(stress):
    """表项为累计得分及达标奖励的期望分子。只计算时间上可达的得分。
    确定输赢时由零起分的线性期望平移即可。
    """
    unit = 1
    last = {s: [x + (BONUS if x >= 76 else 0) for x in range(101)] for s in NEXT}
    result = [last]
    for n in range(1,16):
        layer = {}
        for s, moves in NEXT.items():
            wait = last[moves[0][1]]
            rows = [last[t] for a,t in moves[1:]]
            mean = average(wait[0], [r[1:6] for r in rows], stress)
            step = unit * DEN
            values = [mean + x*step for x in range(76-5*n)]
            for x in range(76-5*n, min(76,101-5*n)):
                values.append(average(wait[x], [r[x+1:x+6] for r in rows], stress))
            values.extend(mean + (x+BONUS)*step for x in range(76,101-5*n))
            layer[s] = values
        unit *= DEN
        last = layer
        result.append(layer)
    return result


@lru_cache(maxsize=16)
def projection(active):
    indexes = []
    for digits in product(range(5), repeat=4):
        code = 0
        for d in active:
            code = 5 * code + digits[d-1]
        indexes.append(code)
    return indexes


def reveal(s2, points, third, remaining, stress, tail, cache):
    """前两动作固定。对每个可行的第四动作和分值，保留第五拍各候选
    曝光收益的逐项最大值。第三拍可同时见到第四、五拍的实际分值。
    """
    matrix = {}
    for c, s3 in NEXT[s2]:
        p = points + third[c]
        for d, s4 in NEXT[s3]:
            if d not in matrix:
                matrix[d] = [[-1]*21 for _ in range(5 if d else 1)]
            for e, s5 in (NEXT[s4] if remaining >= 5 else NEXT[s4][:1]):
                outcomes = tail[s5]
                for k, row in enumerate(matrix[d], int(d != 0)):
                    if e:
                        lo = 5*e - 4
                        row[lo:lo+5] = map(max, row[lo:lo+5], outcomes[p+k+1:p+k+6])
                    else:
                        row[0] = max(row[0], outcomes[p+k])
    profiles = [tuple(matrix[0][0])]
    active = tuple(d for d in matrix if d)
    for d in active:
        profiles = [tuple(map(max, base, shifted)) for base in profiles for shifted in matrix[d]]
    utilities = []
    for profile in profiles:
        value = cache.get(profile)
        if value is None:
            rows = [profile[i:i+5] for i in (1,6,11,16) if profile[i]>=0]
            value = average(profile[0], rows, stress)
            cache[profile] = value
        utilities.append(value)
    return map(utilities.__getitem__, projection(active))


def evaluate(s1, points, second, third, remaining, stress, tail, cache):
    options = [reveal(s2, points+second[b], third, remaining, stress, tail, cache)
               for b,s2 in NEXT[s1]]
    best = list(map(max, *options)) if len(options)>1 else list(options[0])
    if stress:
        return 3*sum(best) + 125*sum(best[::156])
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
    tail = tails(stress)[max(remaining-5, 0)]
    cache = {}
    return max(NEXT[state], key=lambda pair:
               evaluate(pair[1], 76-deficit+current[pair[0]], visible[1], visible[2],
                        remaining, stress, tail, cache))[0]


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
        aim = "按分数缺口和冷却估算达标概率，平局再看均分"
    if action == 0:
        return 0, aim + "，本拍留机等待。"
    return action, f"{aim}，选{action}号机得{visible[0][action]}分。"
