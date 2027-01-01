# 每个整数的千、百、十、个位分别记录花带 3、2、1、0 的右移量。
_pending = []


def _search(edges, low, high, remaining):
    # 空等可以移到路径末尾。先到同一状态的路径可以替代后到的路径。
    previous = [-1] * 10000
    previous[0] = 0
    moves = [4] * 10000
    best = 0
    hits = low[0] + high[0]
    layer = [0]
    for turn in range(remaining):
        if hits == 12 or not layer:
            break
        following = []
        for pos in layer:
            a = pos % 10
            b = pos // 10 % 10
            c = pos // 100 % 10
            d = pos // 1000
            changes = (edges[0][a][b], edges[1][b][c],
                       edges[2][c][d], edges[3][d][a])
            for action, delta in enumerate(changes):
                nxt = pos + delta
                if previous[nxt] >= 0:
                    continue
                previous[nxt] = pos
                moves[nxt] = action
                following.append(nxt)
                count = low[nxt % 100] + high[nxt // 100]
                if count > hits:
                    best, hits = nxt, count
                    if hits == 12:
                        return best, hits, previous, moves
        layer = following
    return best, hits, previous, moves


def _plan(bands, targets, remaining):
    rotations = []
    overlap = []
    changes = []
    for i in range(4):
        row = bands[i]
        cycle = [row[10-k:] + row[:10-k] for k in range(10)]
        rotations.append(cycle)
        overlap.append([sum(a == 255 and b == 70 for a, b in zip(r, targets[i]))
                        for r in cycle])
        unit = 10 ** i
        changes.append([unit] * 9 + [-9 * unit])

    # 一次动作最多移动两条带，判断联动只看主动带移动前的最后一格。
    edges = []
    for i in range(4):
        neighbor = (i + 1) % 4
        table = []
        for k, row in enumerate(rotations[i]):
            delta = changes[i][k]
            if row[9] == 255:
                table.append([delta + x for x in changes[neighbor]])
            else:
                table.append([delta] * 10)
        edges.append(table)

    low = [x + y for y in overlap[1] for x in overlap[0]]
    high = [x + y for y in overlap[3] for x in overlap[2]]
    best, hits, previous, moves = _search(edges, low, high, remaining)

    def state(pos):
        return (rotations[0][pos % 10], rotations[1][pos // 10 % 10],
                rotations[2][pos // 100 % 10], rotations[3][pos // 1000])

    # 逆序保存计划，校验下一次观察后即可从末尾弹出动作。
    rev = []
    cur = best
    while cur != 0:
        action = moves[cur]
        cur = previous[cur]
        reason = f"拉动{action}号带，含本步共拉动{len(rev) + 1}次可对准{hits}处。"
        rev.append((state(cur), targets, action, reason))
    wait = (state(best), targets, 4, f"已达到可得的最高对准数{hits}，空等保持。")
    return [wait] * (remaining - len(rev)) + rev


def decide(rgb):
    bands = tuple(rgb[start:start+30:3] for start in range(0, 240, 60))
    targets = tuple(rgb[start:start+30:3] for start in range(30, 240, 60))
    remaining = rgb[240:300:3].count(240)
    if remaining == 0:
        return 4, "步数已经用完。"
    if len(_pending) != remaining or _pending[-1][:2] != (bands, targets):
        _pending[:] = _plan(bands, targets, remaining)
    return _pending.pop()[2:]
