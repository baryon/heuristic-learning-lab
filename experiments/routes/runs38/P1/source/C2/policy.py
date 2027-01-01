"""按得分从高到低检查终点。四条带的相对相位依次存入个十百千位。"""

_plan = []


def _search(rotations, goals, left):
    hits = []
    inverse = []
    costs = []
    for i, phases in enumerate(rotations):
        holes = [x for x in range(10) if goals[i][x] == 70]
        hits.append([sum(row[x] == 255 for x in holes) for row in phases])
        own, following = 10**i, 10**((i+1) % 4)
        delta, lower = [], []
        crossings = 0
        for p, row in enumerate(phases):
            # 主动带复位到动作前，再用动作前的凸钉判断相邻带是否需要复位。
            back = -own if p else 9*own
            extra = following if phases[p-1][9] == 255 else 0
            delta.append([back + 9*extra] + [back - extra]*9)
            lower.append([p - min(crossings, q) for q in range(10)])
            crossings += row[9] == 255
        inverse.append(delta)
        costs.append(lower)

    # 对总位移 z，步数为总位移和减传动次数。每行传动次数至多为该行
    # 越界总数与下一行位移之小者。用模十相位代替总位移，仍是下界：
    # 补一整圈使位移加十，传出上限至多加三，传入上限至多加六
    # （前一行至多走十四格，任意十格只有三颗凸钉）。
    h0, h1, h2, h3 = costs
    m0, m1, m2, m3 = inverse
    seen = bytearray(10000)
    path = []

    def reach(state, budget):
        if state == 0:
            return True
        if not budget or seen[state] > budget:
            return False
        seen[state] = budget + 1
        a = state % 10
        b = state // 10 % 10
        c = state // 100 % 10
        d = state // 1000
        if h0[a][b] + h1[b][c] + h2[c][d] + h3[d][a] > budget:
            return False
        for action, change in enumerate((m0[a][b], m1[b][c], m2[c][d], m3[d][a])):
            prev = state + change
            if reach(prev, budget - 1):
                path.append((prev, action))
                return True
        return False

    def pairs(i):
        groups = [[] for _ in range(7)]
        scale = 10**i
        for a in range(10):
            for b in range(10):
                groups[hits[i][a] + hits[i+1][b]].append((a + 10*b)*scale)
        return groups

    first = pairs(0)
    second = pairs(2)
    start = sum(row[0] for row in hits)
    for score in range(12, start, -1):
        for k in range(max(0, score-6), min(score, 6)+1):
            for low in first[k]:
                for high in second[score-k]:
                    if reach(low+high, left):
                        return path, low+high, score
    return [], 0, start


def _solve(picture, left):
    rows = [picture[j:j+10] for j in range(0, 80, 20)]
    goals = [picture[j+10:j+20] for j in range(0, 80, 20)]
    rotations = [[row[-i:] + row[:-i] for i in range(10)] for row in rows]
    route, target, best = _search(rotations, goals, left)
    # 以剩余步数和完整可见盘面核对路径，未命中时从实测帧重新规划。
    plan = []
    for step in range(left):
        if step < len(route):
            state, pull = route[step]
            reason = f"拉动第{pull}号花带，含本步共{len(route)-step}步可对准{best}颗。"
        else:
            state, pull = target, 4
            reason = f"已达可行上限{best}颗，空等保持。"
        expected = b''.join(rotations[i][state // (10 ** i) % 10] + goals[i]
                            for i in range(4))
        plan.append((left - step, expected, pull, reason))
    plan.reverse()
    return plan


def decide(rgb):
    global _plan
    picture = rgb[:240:3]
    left = rgb[240::3].count(240)
    if not _plan or _plan[-1][:2] != (left, picture):
        _plan = _solve(picture, left)
    _, _, action, reason = _plan.pop()
    return action, reason
