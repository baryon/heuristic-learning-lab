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



def joint_controls(tables, targets, original):
    """按候选编号存每个刻度的命中集合，保留父版能赢的所有情形。"""
    n = len(tables)
    all_tables = (1 << n) - 1
    keep = perfect = all_tables
    rows = []
    leaves = 1
    for x, target in enumerate(targets):
        masks = [0] * 7
        for i, table in enumerate(tables):
            errors = [abs(z - target) for z in table[7 * x:7 * x + 7]]
            best = min(errors)
            for y, error in enumerate(errors):
                if error == best:
                    masks[y] |= 1 << i
        hit = masks[original[x]]
        keep = (keep & hit) | perfect
        perfect &= hit
        # 同集合只保留最小刻度。若另一刻度包含全部命中且还能多中，
        # 则本刻度在六中胜率或总分上都无优势。
        row = [(y, m) for y, m in enumerate(masks)
               if masks.index(m) == y
               and not any(other != m and m & other == m for other in masks)]
        leaves *= len(row)
        rows.append(row)
    if keep == all_tables or leaves * n > 32768:
        return original

    # 每个前缀只需记住仍未失误、至多失误一次的候选集合。
    # 已失误两次的候选无法再赢，原获胜候选若在其中即可剪枝。
    answer = original
    floor = keep.bit_count()
    best_key = (floor, 0, 0)
    stack = [(all_tables, all_tables, [], [])]
    while stack:
        clean, alive, path, hits = stack.pop()
        row = rows[len(path)]
        for y, mask in row:
            possible = (alive & mask) | clean
            wins = possible.bit_count()
            if possible & keep != keep or wins <= floor or wins < best_key[0]:
                continue
            if len(path) < 6:
                stack.append((clean & mask, possible, path + [y], hits + [mask]))
                continue
            controls = path + [y]
            hits_all = hits + [mask]
            points = sum(100 * sum((m >> i) & 1 for m in hits_all) // 7
                         for i in range(n))
            changed = sum(a != b for a, b in zip(controls, original))
            key = (wins, points, -changed)
            if key > best_key:
                best_key = key
                answer = controls
    return answer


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
    if probe == -3 and len(tables) > 1:
        improved = joint_controls(tables, targets, controls)
        if improved != controls:
            reason = '联合选择七个刻度，在保留逐行方案可获胜的情形下，让更多候选表至少命中六行。'
            controls = improved
    return [probe, table, controls], reason
