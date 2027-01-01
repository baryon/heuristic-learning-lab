"""三拍预览，随后两次按公开分布积分。"""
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


def dominates(one, other):
    """两条前缀的最后一拍都允许重选。每个可行结尾均可替换时，后者冗余。"""
    for state, value in other:
        for alt, gain in one:
            if gain >= value and alt[0] <= state[0] and alt[1] <= state[1] and alt[2] <= state[2] and alt[3] <= state[3]:
                break
        else:
            return False
    return True


def fronts(cool, values):
    # 第二拍决策能看到第四拍，故不同第二拍动作保留各自的第三拍备选集。
    one, two, three = values
    opts = []
    for a, state in moves(cool):
        branches = []
        for b, stage in moves(state):
            choices = tuple((nxt, one[a] + two[b] + three[c]) for c, nxt in moves(stage))
            if any(dominates(prev, choices) for prev in branches):
                continue
            branches = [prev for prev in branches if not dominates(choices, prev)]
            branches.append(choices)
        opts.append((one[a], -a, tuple(branches)))
    out = []
    for item in sorted(opts, reverse=True):
        if not any(all(any(dominates(b, c) for b in prev[2]) for c in item[2]) for prev in out):
            out = [prev for prev in out if not all(any(dominates(b, c) for b in item[2]) for c in prev[2])]
            out.append(item)
    return out


def envelope(choices, tail, need, stress, use_goal):
    # 固定第四拍动作及其分值。按第五拍动作分列，对第三拍取最优。
    scale = SCALE[tail]
    step = 5 if use_goal else 1
    width = 1 + step*4
    mat = [[[-1]*width for _ in range(5 if d else 1)] for d in range(5)]
    for cd, gain in choices:
        for d, after in moves(cd):
            for e, nxt in moves(after):
                pos = 1+(e-1)*step if e else 0
                if not use_goal:
                    base = gain * scale + mean(nxt, tail, stress)
                    for row in mat[d]:
                        if d:
                            base += scale
                        if base > row[pos]:
                            row[pos] = base
                else:
                    points = gain
                    for row in mat[d]:
                        if d:
                            points += 1
                        for k in range(5 if e else 1):
                            total = points + (k+1 if e else 0)
                            value = total * scale + goal(nxt, tail, need-total, stress)
                            if value > row[pos+k]:
                                row[pos+k] = value
    base = tuple(map(max, *(d[0] for d in mat)))
    # 独立四机的 625 个组合按字典序排列。具有同一包络的组合共享后续计算。
    states = [base]
    codes = [0]
    for col in mat[1:]:
        if all(x <= y for x, y in zip(col[-1], base)):
            codes = [k for k in codes for _ in range(5)]
            continue
        bank = {}
        transitions = []
        for state in states:
            transitions.append([bank.setdefault(tuple(map(max, state, row)), len(bank)) for row in col])
        codes = [idx for k in codes for idx in transitions[k]]
        states = list(bank)
    # 第五拍按与第四拍独立的同档分布积分。
    integrated = []
    for state in states:
        if use_goal:
            rows = [state[k:k+5] for k in range(1, 21, 5) if state[k] >= 0]
        else:
            rows = [[v+scale*x for x in range(1, 6)] for v in state[1:] if v >= 0]
        integrated.append(integrate(state[0], rows, stress))
    return [integrated[idx] for idx in codes]


def choose(cool, values, remaining, need, stress):
    best = (-1, -1, 0)
    if remaining < 5:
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
            if remaining == 4:
                base = [-1]*5
                for state, gained in paths.items():
                    for a, after in moves(state):
                        base[a] = max(base[a], gained)
                rows = []
                for v in base[1:]:
                    if v >= 0:
                        rows.append([v+x+BONUS*(v+x>=need) for x in range(1,6)])
                utility = integrate(base[0]+BONUS*(base[0]>=need), rows, stress)
            else:
                utility = max(paths.values())
            best = max(best, (utility, now, -first))
        return -best[2]

    options = fronts(cool, values)
    if len(options) == 1:
        return -options[0][1]
    tail = remaining-5
    use_goal = tail <= COOL and 0 < need <= remaining*5
    for now, neg, branches in options:
        outcomes = [envelope(branch, tail, need, stress, use_goal) for branch in branches]
        # 已知第四拍，尚未知第五拍，取各第二拍动作的条件期望最大值。
        scores = list(map(max, *outcomes)) if len(outcomes) > 1 else outcomes[0]
        utility = 3*sum(scores) + 125*sum(scores[::156]) if stress else sum(scores)
        best = max(best, (utility, now, neg))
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
    elif remaining <= 5 + COOL:
        why = '结合冷却和后续分布，优先争取达标'
    else:
        why = '结合三拍预览和冷却，选择预计总分最高的安排'
    return action, f'{why}，本拍用{action}号机得{values[0][action]}分。'
