def _profiles(scene):
    v = scene["values"]
    k = scene["k"]
    profiles = []
    for rows in range(3, 16):
        rs = [r for r in range(4) if (rows >> r) & 1]
        for cols in range(7, 32):
            cs = [c + 4 for c in range(5) if (cols >> c) & 1]
            if len(rs) * len(cs) < 10:
                continue
            # 静态子矩阵统计。用高分片的行覆盖估计增亮机会。
            cells = sorted(((v[r][c-4], r, c) for r in rs for c in cs), reverse=True)
            top = cells[:8]
            floor, backup = top[-1][0], cells[8][0]
            total = sum(z for z, r, c in top)
            counts = [sum(i == r for z, i, j in top) for r in rs]
            spread = sum(min(n, 2) + .36 * (n >= 3) for n in counts)
            # 弱预报行、列能否在不损失高分片的情形下用两个独立交点覆盖。
            exposure = sum(5 - k[i] for i in rs + cs)
            weights = sorted(((10 - k[r] - k[c] - .49 * max(0, z - backup), r, c)
                              for z, r, c in cells), reverse=True)
            cover = max(u+w for u,r,c in weights[:5] for w,i,j in weights if i != r and j != c)
            penalty = .2 * (exposure - cover)
            slack = total + 1.45 * spread - 70 - 10 * penalty
            profiles.append((slack, total, floor, penalty, rs, cs))
    return sorted(profiles, reverse=True)


def _contrasts(v, k, rs, cs):
    # 同一束光有没有多个可互换的探测点。高可信的束更可能留到分光后。
    signal = 0
    for i in rs + cs:
        if i < 4:
            vals = [v[i][c-4] for c in cs]
        else:
            vals = [v[r][i-4] for r in rs]
        contrasts = [(1 if b >= 9 else .53 if b == 7 else .13) / (1 + .38*abs(a-b-2)) for a in vals for b in vals
                     if a >= 9 and a > b]
        if contrasts:
            signal += (.13, .62, 1)[k[i]-2] * (max(contrasts) + .14 * sum(contrasts)) * (1 if i < 4 else 1.4)
    return signal


def priority(key, scene):
    profiles = _profiles(scene)
    best = profiles[0][0]
    near = profiles[:7]
    if key == "1":
        total = norm = 0.
        for slack, score, floor, penalty, rs, cs in near:
            weight = 2 ** (.8 * (slack - best))
            signal = _contrasts(scene["values"], scene["k"], rs, cs)
            total += weight * (signal + .65 * penalty + .24 * (floor - 8))
            norm += weight
        return total / norm - .16 * abs(best - 11)
    # 原本接近的区域若在均分和最低分的间距上相差较大，改动易使排序翻转。
    gaps = [(s / 8 - f) * p for x,s,f,p,r,c in near]
    density = sum(2 ** (.72 * (x - best)) for x,s,f,p,r,c in near[1:])
    contrast = max(abs(gaps[0] - g) / (1 + best - near[i][0])
                   for i,g in enumerate(gaps[1:], 1))
    # 高分相近的区域若依赖不同的行列，预报失误更可能只伤及其中一方。
    rs, cs = near[0][-2:]
    k = scene["k"]
    turnover = max(sum(5 - k[i] for i in r+c if i not in rs+cs)
                   / (1 + best - x) for x,s,f,p,r,c in near[1:])
    return .85 * gaps[0] + 1.05 * contrast + .30 * density - .15 * best + .40 * turnover

