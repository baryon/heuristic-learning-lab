"""四个十进制位分别表示四条花带相对当前帧的累计右移量。"""

_plan = []


def _ceiling(rotations, hits, left):
    # 每次主动拉动，若不传动，只有自己产生一次非联动位移。
    # 若传动，自己计零，下一行至多计一。因此四行的总费用不超过步数。
    costs = [0]
    for phases, values in zip(rotations, hits):
        least = [left + 1] * 4
        cost = 0
        for row, value in zip(phases, values):
            if cost < least[value]:
                least[value] = cost
            cost += (row[9] != 255)
        # 多转整圈只会多计七次，故只需最短正向位移。
        merged = [left + 1] * (len(costs) + 3)
        for current, used in enumerate(costs):
            if used <= left:
                for extra, more in enumerate(least):
                    if used + more < merged[current + extra]:
                        merged[current + extra] = used + more
        costs = merged
    return max(k for k, cost in enumerate(costs) if cost <= left)


def _solve(picture, left):
    rows = [picture[j:j+10] for j in range(0, 80, 20)]
    goals = [picture[j+10:j+20] for j in range(0, 80, 20)]
    rotations = [[row[-i:] + row[:-i] for i in range(10)] for row in rows]
    hits = []
    moves = []
    for i, phases in enumerate(rotations):
        holes = [x for x, value in enumerate(goals[i]) if value == 70]
        hits.append([sum(row[x] == 255 for x in holes) for row in phases])
        # 加法不能向其他位进位。联动只检查主动带，且按动作前的相位判断。
        own, following = 10 ** i, 10 ** ((i + 1) % 4)
        delta = []
        for pos, row in enumerate(phases):
            pull = own if pos < 9 else -9 * own
            extra = following if row[9] == 255 else 0
            delta.append([pull + extra] * 9 + [pull - 9 * extra])
        moves.append(delta)
    ceiling = _ceiling(rotations, hits, left)
    h0, h1, h2, h3 = hits
    m0, m1, m2, m3 = moves

    parent = [-1] * 10000
    action = bytearray(10000)
    parent[0] = 0
    frontier = [0]
    best, end = -1, 0
    # 任意空等都可挪到末尾，所以同状态最短路支配所有更晚的到达。
    for depth in range(left + 1):
        pending = []
        for state in frontier:
            a = state % 10
            b = state // 10 % 10
            c = state // 100 % 10
            d = state // 1000
            score = h0[a] + h1[b] + h2[c] + h3[d]
            if score > best:
                best, end = score, state
                if best == ceiling:
                    break
            if depth == left:
                continue
            for index, diff in enumerate((m0[a][b], m1[b][c], m2[c][d], m3[d][a])):
                nxt = state + diff
                if parent[nxt] == -1:
                    parent[nxt] = state
                    action[nxt] = index
                    pending.append(nxt)
        if best == ceiling or not pending:
            break
        frontier = pending

    target = end
    route = []
    while end:
        route.append((parent[end], action[end]))
        end = parent[end]
    route.reverse()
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
