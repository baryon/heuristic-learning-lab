"""每行用低十位表示。位 x 对应画面的第 x 列。"""

_plan = []
_goal = ()
_final_hits = 0


def _moves(state, rotate):
    # 先按原图读取全部联动条件。被带动的一行不能再次触发。
    a, b, c, d = state
    aa, bb, cc, dd = rotate[a], rotate[b], rotate[c], rotate[d]
    return (
        (aa, bb if a & 512 else b, c, d),
        (a, bb, cc if b & 512 else c, d),
        (a, b, cc, dd if c & 512 else d),
        (aa if d & 512 else a, b, c, dd),
    )


def _search(start, goal, budget):
    rotate = {}
    hits = [{}, {}, {}, {}]
    for i in range(4):
        row = start[i]
        for _ in range(10):
            hits[i][row] = (row & goal[i]).bit_count()
            rotated = ((row << 1) & 1023) | (row >> 9)
            rotate[row] = rotated
            row = rotated
    ha, hb, hc, hd = hits

    best = start
    count = sum(hits[i][start[i]] for i in range(4))
    depth = 0
    previous = {start: None}
    frontier = [start]
    # 同一图案先到的一条路径可用空等补足时间，支配所有晚到路径。
    for step in range(1, budget + 1):
        if count == 12 or not frontier:
            break
        following = []
        for state in frontier:
            for action, child in enumerate(_moves(state, rotate)):
                if child in previous:
                    continue
                previous[child] = state, action
                following.append(child)
                a, b, c, d = child
                k = ha[a] + hb[b] + hc[c] + hd[d]
                if k > count:
                    best, count, depth = child, k, step
                    if k == 12:
                        break
            if count == 12:
                break
        frontier = following

    # 栈顶始终放下一个动作和执行它之前应看到的图案。
    plan = [(best, 4)] * (budget - depth)
    while best != start:
        best, action = previous[best]
        plan.append((best, action))
    return plan, count


def decide(rgb):
    global _plan, _goal, _final_hits
    rows = tuple(sum(1 << x for x in range(10) if rgb[p + 3*x] == color)
                 for p, color in zip(range(0, 240, 30), (255, 70) * 4))
    state, goal = rows[::2], rows[1::2]
    remaining = rgb[240:261:3].count(240) + rgb[270:291:3].count(240)
    if not remaining:
        return 4, "步数已用完。"
    if (remaining == 14 or len(_plan) != remaining
            or goal != _goal or state != _plan[-1][0]):
        _plan, _final_hits = _search(state, goal, remaining)
        _goal = goal
    _, action = _plan.pop()
    if action == 4:
        return 4, f"已达可得的最高对准数{_final_hits}，空等保持。"
    linked = f"并联动{(action + 1) % 4}号带" if state[action] & 512 else ""
    return action, f"拉动{action}号带{linked}，预计最终对准{_final_hits}处。"
