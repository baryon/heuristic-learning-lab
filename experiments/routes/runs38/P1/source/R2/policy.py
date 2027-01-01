"""对四条花带做逐层搜索，取得最高终分后空等。"""

# 仅暂存本局一条最优路径。帧与预期不符时直接重算。
_pending = {}


def _read_band(rgb, start, color):
    mask = 0
    for x in range(10):
        if rgb[start + 3 * x] == color:
            mask |= 1 << x
    return mask


def _rotations(mask):
    result = []
    for _ in range(10):
        result.append(mask)
        mask = ((mask << 1) & 1023) | (mask >> 9)
    return result


def _costs(scores, links):
    # 某带向右移动 x 格，所经过的联动位都算成可省一次动作。
    # 每多转整圈，得分不变，估计代价增加七，故只需考虑 0 到 9 格。
    costs = []
    for start in range(10):
        row = [0, 15, 15, 15]
        cost = 0
        for shift in range(10):
            idx = (start + shift) % 10
            score = scores[idx]
            if cost < row[score]:
                row[score] = cost
            if not links[idx]:
                cost += 1
        row[2] = min(row[2], row[3])
        row[1] = min(row[1], row[2])
        costs.append(row)
    return costs


def _pair(first, second):
    # 表格下标是两条带合计至少要对准的个数。
    table = {}
    for i, (_, a, b, c) in enumerate(first):
        for j, (_, x, y, z) in enumerate(second):
            table[i, j] = (
                0, min(a, x), min(b, a+x, y), min(c, b+x, a+y, z),
                min(c+x, b+y, a+z), min(c+y, b+z), c+z
            )
    return table


def _possible(first, second, target, left):
    # 实际动作总数 = 总移动量 - 主动带触发联动的次数。
    # 把所有经过的联动位都扣掉，只会低估代价。
    for k in range(min(6, target), max(0, target - 6) - 1, -1):
        if first[k] + second[target - k] <= left:
            return True
    return False


def _plan(bands, goals, left):
    masks = [_rotations(band) for band in bands]
    # 逐带预计算每个旋转量下凸钉与样版孔的重合数。
    scores = [[bin(m & goal).count("1") for m in row]
              for row, goal in zip(masks, goals)]
    s0, s1, s2, s3 = scores
    link0, link1, link2, link3 = [[m & 512 for m in row] for row in masks]
    first = _pair(_costs(s0, link0), _costs(s1, link1))
    second = _pair(_costs(s2, link2), _costs(s3, link3))
    inc = (1, 2, 3, 4, 5, 6, 7, 8, 9, 0)
    start = (0, 0, 0, 0)
    prev = {start: None}
    layer = [start]
    best = start
    hits = -1
    # 同一状态先到的路径可空等，能实现后到路径的全部终局。
    for depth in range(left + 1):
        following = []
        for node in layer:
            a, b, c, d = node
            value = s0[a] + s1[b] + s2[c] + s3[d]
            if value > hits:
                hits = value
                best = node
                if hits == 12:
                    break
            if depth == left:
                continue
            if not _possible(first[a, b], second[c, d], hits + 1, left - depth):
                continue
            # 只检查主动花带动作前的第九列，联动至多发生一次。
            moves = (
                (inc[a], inc[b] if link0[a] else b, c, d),
                (a, inc[b], inc[c] if link1[b] else c, d),
                (a, b, inc[c], inc[d] if link2[c] else d),
                (inc[a] if link3[d] else a, b, c, inc[d]),
            )
            for action, dest in enumerate(moves):
                if dest not in prev:
                    prev[dest] = (node, action)
                    following.append(dest)
        if hits == 12 or not following:
            break
        layer = following

    final = tuple(masks[j][best[j]] for j in range(4))
    path = []
    while best != start:
        parent, action = prev[best]
        path.append((parent, action))
        best = parent
    _pending.clear()
    for i, (node, action) in enumerate(reversed(path)):
        before = tuple(masks[j][node[j]] for j in range(4))
        _pending[(before, goals, left - i)] = (action, hits)
    # 终局的最佳对准数已达到，之后只需空等。
    for remaining in range(1, left - len(path) + 1):
        _pending[(final, goals, remaining)] = (4, hits)
    if left == 0:
        return 4, hits
    return _pending[(bands, goals, left)]


def decide(rgb):
    bands = tuple(_read_band(rgb, y, 255) for y in range(0, 240, 60))
    goals = tuple(_read_band(rgb, y, 70) for y in range(30, 240, 60))
    left = rgb[240:261:3].count(240) + rgb[270:291:3].count(240)
    key = (bands, goals, left)
    if key in _pending:
        action, hits = _pending[key]
    else:
        action, hits = _plan(bands, goals, left)
    if action == 4:
        return 4, "已达可行最高对准数%d，空等保分。" % hits
    return action, "拉动第%d号带，沿最短路径达到%d处对准。" % (action, hits)
