# 单局缓存，仅含按公式生成的表
_tables = []


def profiles(sign):
    result = []
    for center in range(-3, 4):
        distance = []
        for j in range(49):
            delta = j // 7 + sign * (j % 7) - center
            if sign == 1:
                delta -= 6
            distance.append(delta if delta >= 0 else -delta)
        for height in range(3, 7):
            for slope in range(1, 4):
                row = []
                for d in distance:
                    z = height - slope * d
                    row.append(z if z > 0 else 0)
                result.append(row)
    return result


def compatible(seen):
    if not _tables:
        sums = profiles(1)
        diffs = profiles(-1)
        cap = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 9]
        for f in sums:
            for g in diffs:
                _tables.append([cap[f[j] + g[j]] for j in range(49)])
    # 每次只按当前 RGB 筛选，探针被替换也能正常更新
    pool = _tables
    for j, z in seen:
        pool = [t for t in pool if t[j] == z]
    if pool:
        return pool
    # 域外事项，选择实测误差最小者并回填所有实测值
    best = None
    for t in _tables:
        error = 0
        for j, z in seen:
            delta = t[j] - z
            error += delta if delta >= 0 else -delta
        if best is None or error < best:
            best = error
            pool = []
        if error == best:
            adjusted = t[:]
            for j, z in seen:
                adjusted[j] = z
            pool.append(adjusted)
    return pool


def prediction(pool, unknown):
    if len(pool) == 1:
        return pool[0][:], (unknown[0] if len(unknown) > 40 else -3)
    counts = [None] * 49
    powers = {}
    best = None
    probe = -3
    for j in unknown:
        hist = [0] * 10
        for t in pool:
            hist[t[j]] += 1
        counts[j] = hist
        if len(unknown) == 40:
            continue
        # 固定总数时，分组熵最大等价于各组 n 的 n 次幂之积最小
        product = 1
        distinct = 0
        for n in hist:
            if n:
                distinct += 1
                if n not in powers:
                    powers[n] = n ** n
                product *= powers[n]
        # 剩最后一探时，终局可命中的整表数等于非空分组数
        rank = (-distinct, product) if len(unknown) == 41 else (product, -distinct)
        if best is None or rank < best:
            best = rank
            probe = j
    # 先从等概率相容表中选，再以对所有候选的相同格数破平
    best_score = -1
    for t in pool:
        score = 0
        for j in unknown:
            score += counts[j][t[j]]
        if score > best_score:
            best_score = score
            chosen = t
    return chosen[:], probe


def controls(pool, targets):
    commands = []
    for x in range(7):
        loss = []
        for z in range(10):
            delta = z - targets[x]
            loss.append(delta if delta >= 0 else -delta)
        votes = [0] * 7
        base = x * 7
        for t in pool:
            minimum = 10
            for y in range(7):
                value = loss[t[base + y]]
                if value < minimum:
                    minimum = value
            for y in range(7):
                if loss[t[base + y]] == minimum:
                    votes[y] += 1
        pick = 0
        for y in range(1, 7):
            if votes[y] > votes[pick]:
                pick = y
        commands.append(pick)
    return commands


def decide(rgb):
    seen = []
    unknown = []
    targets = []
    for x in range(7):
        base = 27 * x
        targets.append((rgb[base + 21] - 40) // 20)
        for y in range(7):
            red = rgb[base + 3 * y]
            j = 7 * x + y
            if red == 20:
                unknown.append(j)
            else:
                seen.append((j, (red - 40) // 20))
    pool = compatible(seen)
    table, probe = prediction(pool, unknown)
    commands = controls(pool, targets)
    reason = '按斜向光峰叠加筛得%d种解释，逐行选最常命中的刻度。' % len(pool)
    if probe != -3:
        if len(pool) == 1:
            reason += '整表已定，继续核验。'
        else:
            reason += '测第%d格区分候选。' % probe
    return [probe, table, commands], reason
