"""云隙测星。三拍已知、下一拍按规则揭晓，其后将预览近似为两拍一组。"""
from functools import lru_cache

HORIZON = 20
TARGET = 76
COOL = 4
# 新一拍有四份独立分布权重，压力档把一份换成四机共用。
DEN = 4 * 5**4
SCALE = tuple(DEN**n for n in range(HORIZON + 1))
# 用整数表示「胜局数、累计分数」的字典序，每种等权结果至多 100 分。
BONUS = (5 * HORIZON + 1) * SCALE[HORIZON]


@lru_cache(None)
def moves(cool):
    """从当前冷却向量出发的所有不等价动作。"""
    rest = tuple(max(0, c - 1) for c in cool)
    out = [(0, rest)]
    for i, c in enumerate(cool):
        if c == 0:
            out.append((i + 1, rest[:i] + (i + 1,) + rest[i + 1:]))
    return tuple(out)


def integrate(wait, rows, stress):
    """求揭晓一拍后最优效用的加权和。每行是某机得 1 至 5 分对应的效用。"""
    if not rows:
        return wait * DEN
    # 分值越高，原策略仍然可行，故每行效用单调。扫过每个效用断点，
    # 小于等于它的独立组合数为各行计数之积，共值组合数为最小计数。
    counts = [5, 5, 5, 5]
    points = []
    for j, row in enumerate(rows):
        counts[j] = 0
        for value in row:
            points.append((value, j))
    points.sort()
    total = before = 0
    for value, j in points:
        counts[j] += 1
        independent = counts[0] * counts[1] * counts[2] * counts[3]
        if stress:
            mass = 3 * independent + 125 * min(counts)
        else:
            mass = 4 * independent
        if mass > before:
            total += (mass - before) * max(wait, value)
            before = mass
    return total


@lru_cache(None)
def terminal_pair(available, soon, stress):
    """最后两拍都已知时的总分分布，仅需知道每台机在两拍是否可用。
    相机编号在此处可交换，任何一次曝光至少冷却一拍。
    """
    # 第一拍可用机数为 available，第二拍额外解锁 soon 台。
    from itertools import product
    histogram = [0]*11
    for vals in product(range(1, 6), repeat=available):
        w = (3 if stress else 4)*5**(4-available)
        if stress and len(set(vals)) <= 1:
            w += 125 if available else 625
        best = max((0,)+vals)
        # 若第二拍要用第一拍最优的机，第一拍改用次高。
        second = sorted((0,0)+vals)[-2]
        alternatives = available+soon-1 if available else soon
        previous = 0
        for val in range(best, best+6):
            fixed = min(5, val-second) if available else 5
            rest = val-best if alternatives else 5
            independent = rest**alternatives * 5**(4-alternatives)
            if available:
                independent = independent * fixed // 5
            if stress:
                mass = 3*independent + 125*min(fixed,rest)
            else:
                mass = 4*independent
            histogram[val] += w*(mass-previous)
            previous = mass
    return sum(k*n for k,n in enumerate(histogram)), tuple(sum(histogram[k:]) for k in range(11))


def weighted_pair(cool, n, need, stress):
    """枚举两拍可行动作。合并第一拍分值组合中产生相同第二拍备选效用的部分。"""
    tail = n-2
    scale = SCALE[tail]
    step = 5 if need else 1
    size = 1+4*step
    matrices = []
    for a, first in moves(cool):
        mat = [[-1]*size for _ in range(5 if a else 1)]
        for b, nxt in moves(first):
            j = 1+(b-1)*step if b else 0
            if need:
                # 两拍总分至多十种正数。落在同一总分时后续估值相同。
                start = int(bool(a)) + int(bool(b))
                width = 5 if b else 1
                values = [t*scale+goal(nxt, tail, need-t, stress)
                          for t in range(start, start+len(mat)+width-1)]
                for i, row in enumerate(mat):
                    row[j:j+width] = values[i:i+width]
            else:
                base = mean(nxt, tail, stress)
                for row in mat:
                    if a:
                        base += scale
                    row[j] = base
        matrices.append(mat)
    # 从每机最低分出发，依次对第一拍各机的五个分值累加组合数。
    base = tuple(map(max, matrices[0][0], *(m[0] for m in matrices)))
    weights = {base:(3 if stress else 4)*5**(5-len(matrices))}
    for col in matrices[1:]:
        nxt_weights = {}
        for state, weight in weights.items():
            for row in col:
                key = tuple(map(max, state, row))
                nxt_weights[key] = nxt_weights.get(key,0) + weight
        weights = nxt_weights
    if stress:
        for x in range(5):
            key = tuple(map(max, base, matrices[0][0], *(m[x] for m in matrices[1:])))
            weights[key] = weights.get(key,0) + 125
    total = 0
    for state, count in weights.items():
        if need:
            rows = [state[k:k+5] for k in range(1,21,5) if state[k] >= 0]
        else:
            rows = [[v+x*scale for x in range(1,6)] for v in state[1:] if v >= 0]
        total += count*integrate(state[0], rows, stress)
    return total


@lru_cache(None)
def mean(cool, n, stress):
    if n == 0:
        return 0
    if n == 1:
        return integrate(0, [range(1,6)]*cool.count(0), stress)
    if n == 2:
        return terminal_pair(cool.count(0),cool.count(1),stress)[0]
    return weighted_pair(cool, n, 0, stress)


@lru_cache(None)
def goal(cool, n, need, stress):
    if need <= 0:
        return BONUS*SCALE[n] + mean(cool, n, stress)
    if need > 5*n:
        return mean(cool,n,stress)
    if n == 1:
        row = [x+BONUS*(x>=need) for x in range(1,6)]
        return integrate(0, [row]*cool.count(0), stress)
    if n == 2:
        total, tail = terminal_pair(cool.count(0),cool.count(1),stress)
        return total + BONUS*tail[need]
    return weighted_pair(cool, n, need, stress)


def reveal(paths, tail, need, stress):
    """固定首动作。下一次决策能看见第四拍，届时才选第二至四拍路径。"""
    # 一整轮最长冷却内的尾段，用达标概率比较。更早时，组间缺少预览会
    # 累积低估可达分数，改用得分期望度量冷却代价。
    scale = SCALE[tail]
    use_goal = tail <= COOL
    wait = -1
    rows = {}
    for cool, gained in paths.items():
        for action, nxt in moves(cool):
            if not use_goal:
                base = gained * scale + mean(nxt, tail, stress)
                if not action:
                    wait = max(wait, base)
                elif base > rows.get(action, -1):
                    rows[action] = base
            elif not action:
                wait = max(wait, gained*scale + goal(nxt, tail, need-gained, stress))
            else:
                # 只对该相机自己的分值有依赖，按相机逐列合并所有路径。
                row = rows.setdefault(action, [-1]*5)
                for x in range(1, 6):
                    points = gained + x
                    value = points*scale + goal(nxt, tail, need-points, stress)
                    if value > row[x-1]:
                        row[x-1] = value
    if not use_goal:
        options = [[base + x*scale for x in range(1, 6)] for base in rows.values()]
    else:
        options = list(rows.values())
    return integrate(wait, options, stress)


def choose(cool, values, remaining, need, stress):
    best = (-1, -1, 0)
    for first, nxt in moves(cool):
        now = values[0][first]
        paths = {nxt: now}
        for turn in values[1:]:
            further = {}
            for state, gained in paths.items():
                for action, after in moves(state):
                    points = gained + turn[action]
                    if points > further.get(after, -1):
                        further[after] = points
            paths = further
        if remaining <= 3:
            utility = max(paths.values())
        else:
            utility = reveal(paths, remaining - 4, need, stress)
        best = max(best, (utility, now, -first))
    return -best[2]


def decide(rgb):
    red = rgb[::3]
    remaining = HORIZON - red[80:100].count(250)
    if remaining <= 0:
        return 0, '已结算。'
    stress = red[4] == 188
    need = TARGET - red[100:].count(97)
    starts = (0, 20, 40, 60)
    cool = tuple(red[i:i+4].count(242) for i in starts)
    if all(cool):
        return 0, '四机都在冷却，等一拍。'
    values = []
    for t in range(min(3, remaining)):
        x = 5 + t*5
        values.append((0,) + tuple(5 - red[i+x:i+x+5].count(16) for i in starts))
    action = choose(cool, values, remaining, need, stress)
    if not action:
        return 0, '本拍等待，给后续曝光保留可用相机。'
    if remaining <= 3:
        why = '余下分值已知，选总分最高的安排'
    elif remaining <= 4 + COOL:
        why = '结合冷却和后续分布，优先争取达标'
    else:
        why = '结合三拍预览和冷却，选择预计总分最高的安排'
    return action, f'{why}，本拍用{action}号机得{values[0][action]}分。'
