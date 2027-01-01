def _groups(n, k):
    groups = []
    for mask in range(1 << n):
        ids = [i for i in range(n) if mask >> i & 1]
        if len(ids) < 2:
            continue
        pairs = []
        for i in ids:
            for j in ids:
                if i < j:
                    # Total unreliability relative to a k=4 beam.
                    debt = sum(4-k[t] for t in ids if t != i and t != j)
                    pairs.append((i, j, debt))
        groups.append((ids, pairs))
    return groups


def _coverage(v, k):
    # Geometric upper envelopes of eight-cell value, grouped by the
    # four beams for which a disjoint pair of cells can be sacrificed.
    rows = _groups(4, k)
    cols = _groups(5, k[4:])
    by_beams = {}
    for rr, row_pairs in rows:
        for cc, col_pairs in cols:
            if len(rr)*len(cc) < 10:
                continue
            scores = sorted((v[r][c] for r in rr for c in cc), reverse=True)
            cutoff, next_cutoff = scores[8:10]
            # Reward horizontal coverage and penalize needing extra beams.
            quality = sum(scores[:8]) + 1.35*(len(rr)-3) - 3.75*(len(rr)+len(cc)-7)
            for a, b, dr in row_pairs:
                for c, d, dc in col_pairs:
                    x, y = v[a][c], v[b][d]
                    m, n = v[a][d], v[b][c]
                    tax = min(max(0, max(x,y)-cutoff) + max(0, min(x,y)-next_cutoff),
                              max(0, max(m,n)-cutoff) + max(0, min(m,n)-next_cutoff))
                    raw = quality-tax
                    debt = dr+dc
                    score = raw-2.6*debt
                    near = raw-1.25*debt
                    beam = (a,b,c,d)
                    if beam not in by_beams:
                        by_beams[beam] = [score,near]
                    else:
                        record = by_beams[beam]
                        if score > record[0]:
                            record[0] = score
                        if near > record[1]:
                            record[1] = near
    return by_beams


def _edges(v,k,beam):
    a,b,c,d = beam
    # Maximum value of an incident outside cell with a credible opposite
    # beam. The larger of the two split values is normally consumed first.
    s = z = 0.
    for i,j in ((c,d),(d,c)):
        x,y = v[a][i],v[b][j]
        w = 1/(1+max(0,x-6)+max(0,y-6))
        r,t = (a,i) if x>y else (b,j)
        row = max(v[r][u]-1.6*(4-k[u+4]) for u in range(5) if u not in (c,d))
        col = max(v[u][t]-1.6*(4-k[u]) for u in range(4) if u not in (a,b))
        s += w*(max(row,col)+.26*min(row,col))
        z += w
    return s/z


def priority(key,scene):
    v,k = scene['values'],scene['k']
    caps = _coverage(v,k)
    best = max(x[0] for x in caps.values())
    weak = max(x[1] for x in caps.values())
    # The leading intersection is allowed to be ambiguous.
    close = [(b, 1/(1+((best-x[0])/.95)**2)) for b,x in caps.items()
             if x[0] >= best-2.6]
    z = sum(w for b,w in close)
    pressure = 76-best
    if key == '2':
        access = sum(w*_edges(v,k,b) for b,w in close)/z
        return access + .17*pressure
    if key == '3':
        gap = min(best-x[0]+weak-x[1] for x in caps.values())
        return pressure + min(2.5,gap)*1.4 + .50*(weak-best)
    disagreement = 0.
    for (a,b,c,d),w in close:
        for (i,j,l,m),u in close:
            distance = (i not in (a,b))+(j not in (a,b))+(l not in (c,d))+(m not in (c,d))
            disagreement += w*u*distance
    return 2.0*disagreement/(z*z) + .22*pressure
