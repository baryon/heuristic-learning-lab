def _regions(scene):
    values = scene["values"]
    k = scene["k"]
    for nr, nc in ((2, 5), (3, 4), (4, 3), (3, 5), (4, 4), (4, 5)):
        for rm in range(1, 16):
            if rm.bit_count() != nr:
                continue
            rows = [r for r in range(4) if rm >> r & 1]
            for cm in range(1, 32):
                if cm.bit_count() != nc:
                    continue
                cols = [c for c in range(5) if cm >> c & 1]
                points = sorted((values[r][c] for r in rows for c in cols), reverse=True)
                # 粗看高分片分布，不指定分光位置，也不预测后继动作。
                mass = [sum(max(values[r][c]-7, 0) for c in cols) for r in range(4)]
                spread = sum(min(x/6, 1) for x in mass)
                base = sum(points[:8]) + .9 * spread + .15 * sum(points[8:10])
                beams = sorted([(k[r],r) for r in rows])[2:] + sorted([(k[c+4],c+4) for c in cols])[2:]
                burden = sum(5-v for v,i in beams)
                strong = sum(v==4 for v,i in beams)
                yield (base - 2.4*burden, base, burden, strong, rm, cm, spread)

def priority(key, scene):
    values = scene["values"]
    k = scene["k"]
    if key == "2":
        # 首次分光可能揭开一条低可信光束，与高可信预报相交的高分片有机会提早曝光。
        rows = [0.]*4
        for r in range(4):
            for c in range(5):
                a,b = k[r],k[c+4]
                if max(a,b) != 4 or min(a,b) == 4:
                    continue
                degree = sum(v>=9 for v in values[r]) if a<b else sum(rr[c]>=9 for rr in values)
                w = (1 if min(a,b)==2 else .38) * (1 if a<b else .85)
                rows[r] += w * (max(values[r][c]-8, 0)**1.6) * (.6+.16*degree)
        return sum(min(6,x) for x in rows) + .35*max(rows) + .5*k[:4].count(2)
    regions = sorted(_regions(scene), reverse=True)
    top = regions[0]
    close = [s for s in regions if s[0] >= top[0]-3.5]
    difficulty = 72-top[0]
    if key == "1":
        # 多个不同的行列组合适合取高分，且分散度、预报风险不同。
        ties = sum((1-(top[0]-s[0])/4) * (1 + .4*abs(s[2]-top[2]) + .55*abs(s[6]-top[6])) for s in close[1:])
        cross = sum(v>=10 and k[r]+k[4+c]==7 for r,row in enumerate(values) for c,v in enumerate(row))
        return min(6,ties) + .7*cross + .58*k[:4].count(3) + .36*difficulty
    # 二、四格预报差距被压缩时，原本不划算的高分区有多少能反超。
    def discounted(item):
        return item[0] + 1.2*(item[2]-2*(item[4].bit_count()+item[5].bit_count()-4))
    alt = max(regions, key=discounted)
    tension = discounted(alt)-discounted(top) + .55*(top[0]-alt[0])
    weak_cols = k[4:].count(2)
    clash = sum(1 for s in close if s[3]<top[3] and s[1]>top[1])
    return (.9*tension + .5*min(clash,3) + 1.1*weak_cols + .65*k[:4].count(3)
            + 1.3*top[3] + .19*difficulty)
