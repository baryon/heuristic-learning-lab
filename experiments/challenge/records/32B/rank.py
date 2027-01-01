def _groups(n, sizes):
    return [tuple(j for j in range(n) if mask & (1 << j))
            for mask in range(1 << n) if mask.bit_count() in sizes]


def _strengths(scene):
    # Static upper envelopes of compact blocks. Account for sacrificed
    # tiles when giving each axis its two least reliable beams for free.
    k = scene["k"]
    values = scene["values"]
    columns = _groups(5, (3, 4, 5))
    blocks = []
    for rows in _groups(4, (2, 3, 4)):
        for cols in columns:
            if len(rows)*len(cols) < 10 or len(rows)+len(cols) > 8:
                continue
            tiles = sorted((values[r][c], r, c) for r in rows for c in cols)
            top = tiles[-8:]
            total = sum(v for v, r, c in top)
            floor = top[0][0]
            if total < 68:
                continue
            # Are the two least reliable beams on each axis affordable?
            x = sorted(k[r] for r in rows)[:2]
            y = sorted(k[c+4] for c in cols)[:2]
            rp = [(i,j) for i in rows for j in rows if i < j and sorted((k[i],k[j])) == x]
            cp = [(i,j) for i in cols for j in cols if i != j and sorted((k[i+4],k[j+4])) == y]
            spill = tiles[-9][0]
            penalty = min(max(0,values[r][c]-spill) + max(0,values[s][d]-spill)
                          for r,s in rp for c,d in cp)
            total -= min(4, penalty)
            if penalty:
                floor = spill
            beams = sorted((k[r], r) for r in rows)[2:]
            beams += sorted((k[c+4], c+4) for c in cols)[2:]
            chance = 1
            odds = []
            for quality, i in beams:
                chance *= quality / 5
                odds.append((5-quality) / quality)
            one = chance * sum(odds)
            two = chance * sum(x*y for i, x in enumerate(odds) for y in odds[:i])
            mix = sum(sum(r == y for v, y, c in top)**2 for r in rows)
            light = 13.65 - .21 * mix
            # Estimate the support of the two-miss boundary with six hits
            # and a typical number of bright rows. No future observations.
            mean = total / 8
            gap = mean - floor
            margin = 6*mean + .75*light - 70
            tail = min(1, max(0, .5 + (margin + .5*gap)/7))
            single = min(1, max(0, .5 + (7*mean + .875*light - 70)/7))
            safety = chance + one*single + two*tail
            spread = max(0, 1-abs(margin+.5*gap)/5)
            width = gap * two * spread
            importance = [0.0]*9
            for quality, i in beams:
                importance[i] = (5-quality)/5
            # Tied k's can be exchanged. Average their contributions.
            for axis in (rows, tuple(c+4 for c in cols)):
                for j in (2, 3, 4):
                    same = [i for i in axis if k[i] == j]
                    if len(same) > 1:
                        m = sum(importance[i] for i in same) / len(same)
                        for i in same:
                            importance[i] = m
            blocks.append((safety+.001*total, width, importance, mix, penalty, two))
    return sorted(blocks, reverse=True)


def priority(key, scene):
    blocks = _strengths(scene)
    top, width, imp, mix, penalty, two = blocks[0]
    vulnerability = min(.25, max(.025, 1.08-top))
    distinct = change = 0
    for quality, sensitivity, weights, shape, loss, doublerisk in blocks[1:]:
        distance = sum(abs(x-y) for x,y in zip(imp, weights))
        close = 1 / (1 + ((top-quality)/.036)**2)
        distinct = max(distinct, close*(distance+.03*abs(mix-shape)))
        change = max(change, close*(.15+distance)*abs(width-sensitivity))
    if key == "2":
        return vulnerability**.50 * (.07 + width*.48 + change + .055*distinct + .028*penalty)
    return vulnerability**.50 * (.36 + .24*two + .5*distinct + .24*change + .15*penalty)
