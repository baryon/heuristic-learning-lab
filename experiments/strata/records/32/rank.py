def priority(key, scene):
    k = scene["k"]
    val = scene["values"]
    # Compare the geometry of dense submatrices, without choosing any actions.
    blocks = []
    for x in range(16):
        if x.bit_count() < 3:
            continue
        rs = [r for r in range(4) if (x>>r)&1]
        for y in range(32):
            if y.bit_count() < 3 or y.bit_count()+len(rs) < 7:
                continue
            cs = [c for c in range(5) if (y>>c)&1]
            vs = sorted([val[r][c] for r in rs for c in cs], reverse=True)[:8]
            budget = sum(vs)
            floor = vs[-1]
            # Optimistically remove two uncertain beams on each axis.
            risks = sorted(k[r] for r in rs)[2:] + sorted(k[4+c] for c in cs)[2:]
            misses = sum(5-j for j in risks)/5
            # A concentrated block has less access to future bright rows.
            n = [sum((v>floor)+.5*(v==floor) for v in (val[r][c] for c in cs)) for r in rs]
            spread = sum(min(a,2.5) for a in n)*8/sum(n)
            # Low-valued intersections of uncertain beams may be scarce.
            scarce = 0
            for r in rs:
                if k[r] < 4:
                    scarce += max(0,min(val[r][c]+1.5*(k[4+c]-2) for c in cs)-floor)
            for c in cs:
                if k[c+4] < 4:
                    scarce += max(0,min(val[r][c]+1.5*(k[r]-2) for r in rs)-floor)
            quality = budget + 1.1*spread - .25*scarce - 10*misses
            blocks.append((quality,budget,spread,misses,floor))
    blocks.sort(reverse=True)
    quality,budget,spread,misses,floor = blocks[0]
    gap = quality - blocks[1][0]
    close = max(0,2.5-gap)
    weak = .4*(82-budget) + .3*(82-quality)
    if key == '1':
        return weak + .7*(8-spread) + .55*close + .2*misses
    return weak + .4*(8-spread) + .75*close + .55*(budget/8-floor)*misses

