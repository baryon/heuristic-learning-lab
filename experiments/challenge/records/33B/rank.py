def _rectangles(values, k):
    for rm in range(1, 16):
        rows = [i for i in range(4) if (rm >> i) & 1]
        if len(rows) < 2:
            continue
        for cm in range(1, 32):
            cols = [j for j in range(5) if (cm >> j) & 1]
            if len(rows) * len(cols) < 10:
                continue
            # 用前八格估算一个矩形的底分余量。低可信行和列各有两束可免费识别。
            cells = sorted(((values[i][j], i, j) for i in rows for j in cols), reverse=True)
            top = cells[:8]
            total = sum(p for p, i, j in top)
            spread = total / 8 - top[-1][0]
            un = sorted(k[i] for i in rows)[2:] + sorted(k[j+4] for j in cols)[2:]
            risk = sum(5-x for x in un) / 5
            imbalance = sum((sum(i == r for p, i, j in top) - 2)**2 for r in range(4))
            quality = total - 10.8 * risk - .24 * imbalance
            yield quality, spread, risk, rows, cols, top

def _choices(rect, k):
    _, _, _, rows, cols, top = rect
    contrast = 0.
    for beam in rows + [j+4 for j in cols]:
        group = rows if beam < 4 else [j+4 for j in cols]
        if len(group) <= 2:
            continue
        lower = sum(k[g] < k[beam] for g in group)
        ties = sum(k[g] == k[beam] for g in group)
        free = max(0, 2-lower)
        forecast = max(0., 1 - free / ties)
        scores = [p for p, i, j in top if i == beam or j+4 == beam]
        if len(scores) >= 2:
            # 同一束内同时有高低分可选，跨行的亮度也可能不同。
            weight = 1.2 if beam >= 4 else 1.
            contrast += weight * forecast * (5-k[beam]) * (max(scores) - min(scores))
    return contrast

def priority(key, scene):
    k = scene['k']
    rects = list(_rectangles(scene['values'], k))
    peak = max(r[0] for r in rects)
    near = [r for r in rects if peak-r[0] <= 2.]
    if key == '1':
        weights = [1 / (1 + peak-r[0])**2 for r in near]
        choice = sum(_choices(r, k) * w for r, w in zip(near, weights)) / sum(weights)
        return choice + .75 * (72 - peak)
    high = max((r[0] for r in rects if r[1] < 1.8), default=63.)
    low = max((r[0] for r in rects if r[1] >= 1.8), default=63.)
    gap = abs(high-low)
    # 两组接近时，损失按均分计价会使偏好更容易改变。
    return -min(gap, 3.) + .18 * min(len(near), 8) + .12 * (72 - peak)
