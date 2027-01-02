import math

# A row is (arrival, party size, last legal beat), all times zero based.
def _rows(p):
    return [(i, 1 + (x - 1) // 3, min(9, i + (x - 1) % 3))
            for i, x in enumerate(p) if x]


def _measure(frame, rows, u):
    # Only the immediate load of a single observed frame.
    rgb = frame[0]
    n = 0
    free = bool(rgb[31]) and u == 1
    live = []
    for i, s, d in rows:
        color = rgb[3*i + 2]
        if color == 100:
            if free and n + s <= 5:
                n += s
                continue
            free = False
        if color in (100, 40):
            live.append((i, s, d))
    return n, live


def _windows(rows, floor):
    # Static optimistic windows. Earlier parties alive at a proposed date
    # must already have gone (>=2 beats earlier), or fit ahead on that date.
    held = []
    for i, s, d in rows:
        dom = 0
        for a in range(max(i, floor), d + 1):
            need = s
            before = (1 << max(0, a-1)) - 1
            for h, z, e, bits in held:
                if e >= a and not (bits & before):
                    need += z
                    if not (bits & (1 << a)):
                        need = 6
                        break
            if need <= 5:
                dom |= 1 << a
        held.append((i, s, d, dom))
    return held


def _first(bits):
    return (bits & -bits).bit_length() - 1


def _conflict(group):
    # Ordered interval inequalities. Each failed intersection or excess load
    # certifies a required cut in a disjoint range of FIFO boundaries.
    k = len(group)
    if k < 2:
        return False
    lo = [_first(j[3]) for j in group]
    hi = [j[3].bit_length() - 1 for j in group]
    for a in range(k-1):
        seats = 0
        common = 1023
        distance = 0
        for b in range(a, k):
            _, z, _, bits = group[b]
            seats += z
            common &= bits
            if seats > 5 or not common:
                distance += 2
                common, seats = bits, z
            if lo[a] + distance > hi[b]:
                return True
            lo[b] = max(lo[b], lo[a] + distance)
            hi[a] = min(hi[a], hi[b] - distance)
    fixed = [0] * 10
    for (_, s, _, bits), a, b in zip(group, lo, hi):
        span = bits & ((1 << (b+1)) - (1 << a))
        if not span:
            return True
        if not span & (span-1):
            at = span.bit_length()-1
            if fixed[at] + s > 5 or (at > 0 and fixed[at-1]) or (at < 9 and fixed[at+1]):
                return True
            fixed[at] += s
    return False


def _debt(rows):
    # Each certificate is a set of parties of which at least one must be lost.
    # Use contiguous ranges in several price / deadline classes.
    n = len(rows)
    if n < 2:
        return 0
    weights = [j[1] for j in rows]
    deps = []
    for b, (_, _, _, bits) in enumerate(rows):
        m = 1 << b
        for a in range(b):
            if rows[a][2] >= bits.bit_length()-1:
                m |= deps[a]
        deps.append(m)
    certs = set()
    seen = {}
    classes = {tuple(range(n)), tuple(i for i in range(n) if weights[i] >= 2),
               tuple(i for i in range(n) if weights[i] >= 3),
               tuple(i for i in range(n) if rows[i][3].bit_count() == 1)}
    # A charge excluding an unrelated single party can be combined
    # with the cost borne by that party without charging it twice.
    for omit in range(1,n-1):
        classes.add(tuple(i for i in range(n) if i != omit))
    for cls in classes:
        for x in range(len(cls) - 1):
            support = forced = 0
            for b in cls[x:]:
                support |= 1 << b
                forced |= deps[b]
                if forced not in seen:
                    seen[forced] = _conflict([rows[i] for i in range(n) if forced & (1 << i)])
                if seen[forced]:
                    certs.add(support)
                    break
    if not certs:
        return 0
    bands = []
    for m in sorted(certs):
        members = tuple(i for i in range(n) if m & (1 << i))
        bands.append((members[0], members[-1]+1, min(weights[i] for i in members), members))
    # Sum independent charges on disjoint intervals. If one particular team
    # pays, charges that do not mention that team still remain.
    outside = []
    for i in range(n):
        pref = [0]*(n+1)
        for a, b, w, members in bands:
            if i not in members:
                pref[b] = max(pref[b], max(pref[:a+1])+w)
        outside.append(max(pref))
    return max(min(weights[i]+outside[i] for i in members)
               for a, b, w, members in bands)


def _expense(rows, floor):
    w = _windows(rows, floor)
    active = [j for j in w if j[3]]
    sunk = sum(j[1] for j in w if not j[3])
    debt = _debt(active)
    return sunk + debt, debt, active


def _signature(rows, floor):
    # Past and unreachable teams cannot affect the controller in a later
    # service opportunity. Match only the still relevant demand.
    return tuple((max(floor, i), i, s, d) for i, s, d in rows if d >= floor)


def _observed(trace):
    rows = _rows(trace['p'])
    steps = trace['steps']
    n, left = _measure(steps[-1], rows, steps[-1][1])
    score = steps[-1][0][32] // 8 + n
    missed = {i for i, s, d in left}
    missed.update(i for i, s, d in rows if steps[-1][0][3*i+2] == 255)
    anchors = []
    for t, (rgb, u, msg) in enumerate(steps[:-1]):
        after = steps[t+1][0]
        remaining = [(i, s, d) for i, s, d in rows if after[3*i+2] in (100, 40)]
        at = t+1 + int(not after[31])
        anchors.append((_signature(remaining, at), score - after[32]//8))
    anchors.append(((), 0))
    return score, missed, anchors


def _parity(rows, parity):
    # Pressure on just one parity of the calendar, as a soft statistic.
    bad = 0
    fixed = [0]*10
    price = [5]*10
    mask = 341 << parity
    for i, s, d, bits in rows:
        m = bits & mask
        if not m:
            bad += s
        elif not m & (m-1):
            a = _first(m)
            fixed[a] += s
            price[a] = min(price[a], s)
    return bad + sum(max(z-5, w) for z, w in zip(fixed, price) if z > 5)


def _estimate(w, ready, debt, margin, missed, needed, gain, changed):
    # Aggregate risk of the frozen continuation. No action sequence is fitted.
    if not w:
        return .999
    first = min(_first(r[3]) for r in w)
    flag = 1 << first
    rush = sum(s for i, s, d, m in w if m == flag)
    load = sum(s for i, s, d, m in w if m & flag)
    near = sum(s for i, s, d, m in w if m & (3*flag))
    phase = first % 2
    focus = min(.96, .07 + .55*(rush > 0) + .06*load + .05*max(near-4, 0))
    hit = max(0, _parity(w, phase)-debt)
    flip = max(0, _parity(w, 1-phase)-debt)
    # Long gaps weaken phase evidence.
    lock = sum(1 for i,s,d,m in w if m.bit_count() == 1)
    density = min(1., len(w)/(10-first))
    weight = .46 + .32*density + .22*lock/len(w)
    danger = weight*(focus*min(hit,4)+(1-focus)*min(flip,4))
    recourse = sum(s/(1 + .48*(_first(m)-first)) for i,s,d,m in w if i in missed)
    exposure = sum(1 for i,s,d,m in w if i in missed and _first(m) > first+2)
    risk = .052 * max(0,len(w)-2) + .075 * debt + .05 * exposure
    risk += .38 * max(0, danger - .58*margin)
    adjacent = sum(s for i,s,d,m in w if m == flag*2)
    if rush and adjacent:
        risk += .56 * max(0, adjacent-rush-margin)
    if rush and first == 9:
        risk *= .12
    risk += .10 * max(0, needed - recourse)
    if not gain:
        risk += .105
    if first > ready:
        risk += .09
    if not changed:
        risk += .18
    risk = risk/(1 + .57*max(0,margin))
    return min(.98, max(.035, math.exp(-risk)))


def pick(case):
    f = case['failed']
    steps = f['steps']
    rows = _rows(f['p'])
    total = sum(s for i,s,d in rows)
    budget = total//5
    root = _expense(rows, 0)[0]
    scored, missed, observed = _observed(f)
    needed = total - budget - scored
    control = case['control']
    other = _observed(control)[2] if control else None
    # If even the original windows cannot reach a beat, a later segment
    # starting after that empty beat has an unaffected, observed score loss.
    gaps = [a for a in range(10) if not any(i <= a <= d for i,s,d in rows)]
    candidates = []
    for t, frame in enumerate(steps):
        rgb, u0, reason = frame
        if not rgb[31] or 100 not in rgb[2:30:3]:
            continue
        u = 1-u0
        n, remaining = _measure(frame, rows, u)
        ready = t+1+int(n > 0)
        earned = rgb[32]//8 + n
        paid = total - earned - sum(s for i,s,d in remaining)
        charge, debt, w = _expense(remaining, ready)
        bound = max(root, paid + charge)
        alternate = bound
        gap = next((g for g in gaps if g > t), 10)
        if gap < 10:
            after = sum(s for i,s,d in rows if i > gap and i in missed)
            charge, debt, w = _expense([r for r in remaining if r[0] < gap], ready)
            alternate = max(bound, paid + charge + after)
        sig = _signature(remaining, ready)
        exact = None
        if sig == observed[t][0]:
            exact = earned + observed[t][1]
        elif other and sig == other[t][0]:
            exact = earned + other[t][1]
        old_n, old_remaining = _measure(frame, rows, u0)
        base_paid = total - rgb[32]//8 - old_n - sum(s for i,s,d in old_remaining)
        old_bound = base_paid + _expense(old_remaining, t+1+int(old_n>0))[0]
        gain = old_bound > alternate
        nearby_miss = any(i in missed and _first(m) <= ready+1 for i,s,d,m in w)
        p = _estimate(w, ready, debt, budget-alternate, missed, needed, gain, nearby_miss)
        if alternate > budget:
            p = 0.
        if exact is not None:
            p = float(exact >= total-budget)
        candidates.append((p, -alternate, -bound, old_bound, t, u, n, ready, exact))
    if not candidates:
        return dict(t=0,u=1-steps[0][1],prob=0.,solvable=False,why='全程没有可改变的载客机会，预计无法达标。')
    best_possible = min(-a[2] for a in candidates)
    possible = best_possible <= budget
    p, neg, neg_bound, old, t, u, n, ready, exact = max(candidates)
    act = ('发车送走%d人' % n) if u else '等一拍'
    if exact is not None and p > 0:
        tail = '剩余需求与成功邻局一致，按已见增分预计共送%d人，达标。' % exact
    elif not possible:
        tail = '所有首次有效改动都至少损失%d人，预计无解。' % best_possible
    elif exact is not None:
        tail = '对照已见剩余需求，预计共送%d人，仍未达标。' % exact
    elif -neg > budget:
        tail = '计入独立时段后损失至少%d人，预计不能达标。' % (-neg)
    else:
        tail = '计入独立时段后至少损失%d人，预计%s。' % (-neg,'能达标' if p>=.5 else '仍难达标') if neg != neg_bound else ('预计能达标。' if p>=.5 else '预计仍难达标。')
    floor_text = ('最早第%d拍可再发车。' % (ready+1)) if ready < 10 else '之后已无班次。'
    why = ('第%d拍改为%s，%s按队序、时限与座位算，原动作和改动各至少损失%d人、%d人，最多可失%d人。%s'
           % (t+1, act, floor_text, max(root,old), -neg_bound, budget, tail))
    return dict(t=t,u=u,prob=round(p,3),solvable=possible,why=why)
