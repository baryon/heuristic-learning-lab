"""云隙测星。三拍可见搜索，第四拍按公开分布积分，更远处近似为逐拍揭晓。"""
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
def mean(cool, n, stress):
    """未知尾段只见当拍的最优期望得分，分母为 SCALE[n]。"""
    if n == 0:
        return 0
    scale = SCALE[n-1]
    rows = []
    for action, nxt in moves(cool):
        base = mean(nxt, n-1, stress)
        if action == 0:
            wait = base
        else:
            rows.append([base + x * scale for x in range(1, 6)])
    return integrate(wait, rows, stress)


@lru_cache(None)
def goal(cool, n, need, stress):
    """结算临近时保留达标概率。已达标或必定失败时转为求期望得分。"""
    if need <= 0:
        return BONUS * SCALE[n] + mean(cool, n, stress)
    if need > 5*n:
        return mean(cool, n, stress)
    scale = SCALE[n-1]
    rows = []
    for action, nxt in moves(cool):
        if action == 0:
            wait = goal(nxt, n-1, need, stress)
        else:
            rows.append([goal(nxt, n-1, need-x, stress) + x*scale
                         for x in range(1, 6)])
    return integrate(wait, rows, stress)


def reveal(paths, tail, need, stress):
    """固定首动作。下一次决策能看见第四拍，届时才选第二至四拍路径。"""
    # 一整轮最长冷却内的尾段，用达标概率比较。更早时，逐拍揭晓会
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
