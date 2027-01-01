def priority(key, scene):
    k = scene['k']
    v = scene['values']
    # Compare the distribution of high scores across rectangles.
    # Ignore which two cells are consumed by splits, so this is an
    # optimistic structural feature, not a simulated opening.
    compact = []
    wider = []
    for x in range(16):
        nr = x.bit_count()
        if nr < 3:
            continue
        rows = [r for r in range(4) if (x >> r) & 1]
        for y in range(32):
            area = nr * y.bit_count()
            if area < 12:
                continue
            cols = [c for c in range(5) if (y >> c) & 1]
            top = sorted([v[r][c] for r in rows for c in cols], reverse=True)[:8]
            kr = sorted(k[r] for r in rows)[2:]
            kc = sorted(k[c+4] for c in cols)[2:]
            burden = sum(5-j for j in kr + kc)
            proxy = sum(top) - 2*burden - 1.5*(4-nr)
            entry = (proxy, top[-1], burden)
            if area == 12:
                compact.append(entry)
            else:
                wider.append(entry)
    best = max(compact)[0]
    all_best = max(best, max(wider)[0])
    close = sum(a >= best - 1 for a, b, d in compact)
    weak = sum(1/(1+abs(best-a)) for a,b,d in compact if a < best-1)
    pressure = max(0, 74-all_best)
    counts = [sum(a >= 9 for a in row) for row in v]
    if key == '1':
        # Several close alternatives, with limited freedom to collect bonuses.
        uneven = sum(abs(n-2.5) for n in counts)
        risky = sum(min(v[i])-5 for i in range(4) if k[i] <= 3)
        return min(close,6) + .22*weak + .5*pressure + .38*uneven + .38*risky
    # A narrow rectangle with a cheap floor competes with a broad one
    # that requires more guesses. A cost change can reverse their order.
    tension = max((d2-d1)*(b2-b1)/(1+abs(a1-a2)+all_best-max(a1,a2))
                  for a1,b1,d1 in compact for a2,b2,d2 in wider)
    floors = len({b for a,b,d in compact+wider if a >= all_best-2})
    return .9*min(close,6) + .5*tension + 1.2*floors + .24*pressure + .1*weak
