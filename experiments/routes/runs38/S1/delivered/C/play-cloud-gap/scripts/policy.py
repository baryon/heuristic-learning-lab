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


def choose(state, visible, remaining, stress, deficit):
    current = visible[0]
    if remaining <= 3:
        return max(NEXT[state], key=lambda pair:
                   current[pair[0]] + exact(pair[1], visible[1:remaining]))[0]
    goal = deficit if remaining <= 5 else None
    unit, tail = tails(stress)[max(remaining - 5, 0)]
    cache = {}
    best_value = -1
    best_action = 0
    for a, s1 in NEXT[state]:
        value = evaluate(s1, current[a], visible[1], visible[2], remaining,
                         stress, goal, unit, tail, cache)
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
    elif remaining <= 5:
        aim = "按未知分布优先争取达标，同概率再比均分"
    else:
        aim = "结合三拍预告、随后两拍分布与冷却代价比较期望总分"
    if action == 0:
        return 0, aim + "，本拍留机等待。"
    return action, f"{aim}，选{action}号机得{visible[0][action]}分。"
