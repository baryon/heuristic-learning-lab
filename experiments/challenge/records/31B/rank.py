def _cores(s):
    grid, k = s['values'], s['k']
    # A core is a dense rectangle with two disjoint low-value spare cells.
    # Measure the tradeoff between the other cells' point values and the
    # reliability of beams outside those spares. No hidden state is used.
    rows = [tuple(i for i in range(4) if m >> i & 1) for m in range(16) if m.bit_count() >= 2]
    cols = [tuple(i for i in range(4,9) if m >> (i-4) & 1) for m in range(32) if m.bit_count() >= 3]
    out = {}
    for rr in rows:
        for cc in cols:
            n = len(rr)*len(cc)
            if n < 10 or len(rr)+len(cc) > 8:
                continue
            cells = sorted(((grid[r][c-4],r,c) for r in rr for c in cc), reverse=True)
            spare = [e for e in cells if e[0] <= 9]
            for i,(u,a,b) in enumerate(spare):
                for v,x,y in spare[i+1:]:
                    if a == x or b == y:
                        continue
                    anchors = (a,b,x,y)
                    rest = tuple(j for j in rr+cc if j not in anchors)
                    # Probability of at most one error on the other beams.
                    p0, odds = 1, 0
                    for j in rest:
                        p0 *= k[j]/5
                        odds += (5-k[j])/k[j]
                    p1 = p0*odds
                    keep = [(w,r,c) for w,r,c in cells if (r,c)!=(a,b) and (r,c)!=(x,y)][:8]
                    total = sum(w for w,r,c in keep)
                    breadth = sum(min(2,sum(r==j for w,r,c in keep)) for j in rr)
                    # Point cushion allowing one miss and typical row bonuses.
                    margin = total + .94*breadth - 75.8 + .35*(9-keep[-1][0])
                    safety = p0 + p1 * (1 - .5 ** (max(.1,margin+3)*.76))
                    safety += .0015*(total + breadth) - .0003*(u+v)
                    if anchors not in out or safety > out[anchors][0]:
                        out[anchors] = safety, rest, keep, margin, p0+p1
    return out

def priority(key, scene):
    k = scene['k']
    cores = _cores(scene)
    if not cores:
        return 0.
    best = max(q[0] for q in cores.values())
    weight = 0.
    beams, anchors = [0.]*9,[0.]*9
    wide = wide2 = early = pressure = tension = 0.
    for (a,b,x,y),(quality,rest,keep,margin,rel) in cores.items():
        if quality < best-.06:
            continue
        wt = 0.5 ** ((best-quality)*80)
        weight += wt
        for j in rest:
            beams[j] += wt
        for j in (a,b,x,y):
            anchors[j] += wt
        cross = [0]*4
        first = [0]*4
        high = [0]*4
        low = [0]*4
        for w,r,c in keep:
            if r in (a,x) or c in (b,y):
                cross[r] = max(cross[r],w)
            if (r==a and c in rest) or (c==b and r in rest):
                j = c if r==a else r
                first[r] = max(first[r],(w-5)*(k[j]-1)/3)
            if (r in (a,x) and c in rest) or (c in (b,y) and r in rest):
                j = c if r in (a,x) else r
                if k[j]==4:
                    high[r] = max(high[r],w-5)
            if (r in (a,x) and c in (b,y)):
                low[r] = max(low[r],w-5)
        # Availability of good cells by row and how much it changes
        # between similarly strong rectangles.
        access = sum(max(0,z-7) for z in cross)
        wide += wt*access
        wide2 += wt*access*access
        pressure += wt*(max(0,5-margin)+5*(.896-rel))
        early += wt*sum((first[j]/6)**1.6/(1+.3*max(0,cross[j]-9)) for j in range(4))
        tension += wt*(sum(high)/4 + sum(low)/5 + sum(max(0,h-z) for h,z in zip(high,low))/10)
    diversity = sum((b/weight)*(1-b/weight) for b in beams)
    ambiguity = sum((b/weight)*(1-b/weight) for b in anchors)
    variation = max(0,wide2/weight - (wide/weight)**2)**.5
    pressure /= weight
    if key == '1':
        return (weight**.35 + .62*ambiguity + .52*diversity + .37*variation
                + .21*pressure - .07*wide/weight)
    if key == '2':
        return early/weight * (1 + .24*pressure + .21*diversity) / (1+.08*wide/weight)
    return (tension/weight + .35*k[4:].count(2) + .3*k[4:].count(4)
            + .7*pressure + .6*diversity + .25*variation)
