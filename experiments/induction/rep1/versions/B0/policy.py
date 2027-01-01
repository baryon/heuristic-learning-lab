"""纸镇夜灯，被动采样。每台设备单独做离散逆推。"""


def stripes(direction):
    # 两个对角坐标都相对网格中心计量，参数依次为峰位、峰高、斜率。
    positions = [(x - 3) + direction * (y - 3)
                 for x in range(7) for y in range(7)]
    return tuple(tuple(max(0, height - slope * abs(p - center))
                       for p in positions)
                 for center in range(-3, 4)
                 for height in range(3, 7)
                 for slope in range(1, 4))


UP = stripes(1)
DOWN = stripes(-1)
CAP = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 9)


def compatible(observed):
    # 较亮的格先筛，减少早期判别的工作量。
    tests = sorted(((z, j) for j, z in observed.items()), reverse=True)
    peak, pos = tests[0]
    rest = tests[1:]
    solutions = []
    for a in UP:
        if a[pos] > peak:
            continue
        for b in DOWN:
            if CAP[a[pos] + b[pos]] != peak:
                continue
            for z, j in rest:
                if CAP[a[j] + b[j]] != z:
                    break
            else:
                solutions.append([CAP[u + v] for u, v in zip(a, b)])
    if solutions:
        return solutions, True
    # 假设外的观测也须完整作答。
    loss = len(tests) + 1
    for a in UP:
        for b in DOWN:
            errors = sum(CAP[a[j] + b[j]] != z for z, j in tests)
            if errors < loss:
                loss = errors
                nearest = [CAP[u + v] for u, v in zip(a, b)]
    for j, z in observed.items():
        nearest[j] = z
    return [nearest], False


def forecast(tables):
    if len(tables) == 1:
        return tables[0]
    counts = [[0] * 10 for j in range(49)]
    for table in tables:
        for hist, z in zip(counts, table):
            hist[z] += 1
    # 整表等可能。只在完整候选间按逐格边际命中的期望打破平局。
    return max(tables, key=lambda t: sum(hist[z] for hist, z in zip(counts, t)))


def choose_controls(tables, targets):
    controls = []
    for x, target in enumerate(targets):
        cost = [abs(z - target) for z in range(10)]
        votes = [0] * 7
        for table in tables:
            row = table[7 * x:7 * x + 7]
            best = min(cost[z] for z in row)
            for y, z in enumerate(row):
                if cost[z] == best:
                    votes[y] += 1
        controls.append(votes.index(max(votes)))
    return controls


def decide(rgb):
    observed = {}
    targets = []
    for x in range(7):
        offset = 27 * x
        for y in range(7):
            p = offset + 3 * y
            if rgb[p + 1] == 190:
                observed[7 * x + y] = (rgb[p] - 40) // 20
        targets.append((rgb[offset + 21] - 40) // 20)
    tables, exact = compatible(observed)
    table = forecast(tables)
    controls = choose_controls(tables, targets)
    probe = -3 if len(observed) >= 9 else -1
    if exact:
        reason = '双向斜纹相加封顶，符合读数的组合有' + str(len(tables)) + '种。逐行选择最常命中的刻度。'
    else:
        reason = '暂无完全相容的斜纹组合，按最少失配补表并保留实测值。'
    return [probe, table, controls], reason
