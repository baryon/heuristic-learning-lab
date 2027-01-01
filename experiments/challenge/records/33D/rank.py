def priority(key, scene):
    table, k = scene["values"], scene["k"]
    lines = list(table) + list(zip(*table))
    # 同一束光同时有略低、略高的候选片。相交束越不可信，越可能已用分光揭示。
    pairs = 0
    for i, line in enumerate(lines):
        if k[i] < 3:
            continue
        others = k[4:] if i < 4 else k[:4]
        for h, high in enumerate(line):
            for l, low in enumerate(line):
                if low < 7 or high <= low:
                    continue
                delta = high - low
                pairs += ((5-k[i]) * (6-others[h]) * (6-others[l]) *
                          (high-8) / (1 + .55 * abs(delta-2)))
    # 按高分片分布、次低可信度和可用低分片估算大致难度。
    best = -100
    blocks = []
    for rm in range(1, 16):
        rr = [r for r in range(4) if rm >> r & 1]
        if len(rr) < 2:
            continue
        for cm in range(1, 32):
            cc = [c for c in range(5) if cm >> c & 1]
            if len(rr)*len(cc) < 10:
                continue
            ks = sorted(k[r] for r in rr)[2:] + sorted(k[c+4] for c in cc)[2:]
            burden = sum(5-x for x in ks) / 5
            values = sorted((table[r][c] for r in rr for c in cc),reverse=True)
            top = sum(values[:8])
            gap = top/8 - values[7]
            quality = top - 9*burden + 1.5*len(rr)
            near = 1 / (1 + .15*abs(top - 80))
            best = max(best,quality)
            blocks.append((quality, gap, burden, near, rm, cm))
    diversity = sum((max(row)-min(row)) for row in lines)
    if key == "1":
        return pairs - 15*(best-74) + 1.2*diversity
    # 估计次优和最优区域可互换的程度，强调失分估计对低分片格外敏感的结构。
    crowd = 0
    floor = 0
    for quality, gap, burden, near, rm, cm in blocks:
        close = max(0, 1-(best-quality)/5)
        crowd += close
        floor += close*gap*burden*near
    weak = sum(min(row) for i,row in enumerate(lines) if k[i] < 4)
    return 1.5*floor/(1+crowd) + .8*crowd**.5 + .25*(weak-34) - .42*(best-74)
