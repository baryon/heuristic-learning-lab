import math

F = range(3)
SUN = (0, 0, 1, 2, 2, 1, 0, 1, 2, 1)


def stock(rgb):
    return tuple(rgb[3*i+2]//25 for i in F)


def cuts(need, credits):
    # 必要的累计供给不等式。整数化时只按水量分组。
    out = set()

    def cover(r, c, strong):
        if r <= 0:
            return
        c = tuple(min(r, x) for x in c)
        out.add((r, c))
        k = 0
        rem = r
        for x in sorted(c, reverse=True):
            if rem <= 0:
                break
            k += 1
            rem -= x
        out.add((k, tuple(int(x > 0) for x in c)))
        if strong:
            for g in range(2, min(r, max(c)+1)):
                z = r % g
                if z:
                    a = tuple((x//g)*z+min(z, x%g) for x in c)
                    b = (r//g+1)*z
                    out.add((b, a))

    cover(need, credits, True)
    for limit in set(credits):
        if limit > 0:
            rest = need-sum(x for x in credits if x < limit)
            cover(rest, [x if x >= limit else 0 for x in credits], False)
    for j, x in enumerate(credits):
        if 0 < x < need:
            c = list(credits)
            c[j] = 0
            cover(need-x, c, False)
    return sorted(out)


def bound(rows, cost):
    # 只调整必要条件的非负权重。每一天组合后的最高可计贡献
    # 减去该日的偏离代价后，由一个非负上界吸收。
    n = len(cost[0])
    pairs = [(i, j) for i in F for j in range(n)]
    a = []
    for i, j in pairs:
        col = [c[j] if h == i else 0 for h, b, c in rows]
        a.append(col + [-int(t == j) for t in range(n)] +
                 [cost[i][j] + 0.000001*(1 + j*3+i)**1.5])
    z = [b for h,b,c in rows] + [-1]*n + [0]
    upper = sum(max(cost[i][j] for i in F) for j in range(n))
    for _ in range(144):
        # 连续权重线性规划。无界意味着有矛盾证书。
        v = max(z[:-1])
        if v <= 1.e-8:
            break
        e = z.index(v)
        pos = [(max(0, row[-1])/row[e], k)
               for k, row in enumerate(a) if row[e] > 1.e-9]
        if not pos:
            return None
        k = min(pos)[1]
        r = a[k]
        scale = 1.0/r[e]
        r[e] = 1
        r = [x*scale for x in r]
        a[k] = r
        for l, row in enumerate(a):
            if l == k or abs(row[e]) < 1.e-11:
                continue
            v = row[e]
            row[e] = 0
            a[l] = [x-v*y for x,y in zip(row,r)]
        v = z[e]
        z[e] = 0
        z = [x-v*y for x,y in zip(z,r)]
        if -z[-1] > upper+.005:
            return None
    return max(0, -z[-1]-.0002)


def assess(w, q, light, greedy, actual):
    n = len(q)
    if not n:
        return 0
    # d[i][j] 为前 j 个供水日的总需水
    d = [[j + 3*light[:j].count(i) for j in range(n+1)] for i in F]
    accessible = [[True]*n for _ in F]
    cost = [[0.0]*n for _ in F]
    rows = []
    for j, sun in enumerate(light):
        if not greedy:
            break
        # 无需逐日推演，直接用各段来水量和累计需求限定存水范围
        total = sum(w) + sum(q[:j]) - 6*j
        high = min(10, w[sun]+sum(q[:j])-d[sun][j],
                   total-sum(max(0,w[k]-d[k][j]) for k in F if k != sun))
        # 日照田存水多，同时别的田水少，日照田主动接水的把握会下降。
        near = min(abs(w[k]-d[k][j]-1) for k in F if k != sun)
        cost[sun][j] = .23*max(0,w[sun]-d[sun][j]-3)*math.exp(-near)/(1+j)
        if j:
            high = min(high, 6 if light[j-1] == sun else 9)
        for i in F:
            if i == sun:
                continue
            base = w[i]-d[i][j]
            low = max(0, base)
            if base < 0:
                # 低流量日即使全给该田也不够，就至少要用一次更大的水。
                big = [x for x in q[:j] if x > -base]
                if big and sum(x for x in q[:j] if x <= -base) < -base:
                    low = max(0, min(10-d[i][j], base+min(big)))
            # 非日照田若有余水，日照田必须能有富余才有机会
            if low >= 3 or low >= 2 and high <= 8 or low >= 1 and high <= 4:
                accessible[i][j] = False
            # 两次入水间用水太少时，非日照田不能同时占用两日额度。
            # 一次入水后的总存量至少等于那天的来水量，封顶也成立。
            if accessible[i][j]:
                for k in range(j):
                    if accessible[i][k] and q[k] > d[i][j]-d[i][k]+2:
                        rows.append((i,-1,tuple(-int(l == k or l == j) for l in range(n))))
            if low >= 2:
                penalty = 1.45
            elif low:
                penalty = 0.78
            elif base < 0:
                penalty = .25 if -base in q[:j] else .39
            else:
                penalty = .02
            if j < len(actual) and actual[j] == i:
                penalty *= .74
            if w[sun]-d[sun][j] >= 5:
                penalty *= .48
            cost[i][j] = penalty

    for end in range(1, n+1):
        if sum(max(0,d[i][end]-w[i]) for i in F) > sum(q[:end]):
            return None
        for i in F:
            for start in range(end):
                # 区间左端之前即使灌到满，扣掉前一天的用水后仍有上限
                r = d[i][end] - (w[i] if not start else d[i][start-1]+10)
                if r <= 0:
                    continue
                c = tuple(min(q[j], d[i][end]-d[i][j])
                          if start <= j < end and accessible[i][j] else 0
                          for j in range(n))
                if sum(c) < r:
                    return None
                for b, coeff in cuts(r,c):
                    rows.append((i,b,coeff))
    if not rows:
        return 0
    return bound(rows, cost)


def pick(case):
    failed = case["failed"]
    steps = failed["steps"]
    p = failed["p"]
    q = [x+1 for x in p[3:9]]+[4]
    light = [SUN[(p[9]+j)%10] for j in range(7)]
    solvable = assess(tuple(p[:3]), q, light, False, []) is not None
    old = [x[1] for x in steps]
    last = len(steps)-1
    rgb = steps[last][0]
    thin = [i for i in F if stock(rgb)[i] < rgb[12+i*3]//60]
    control = case["control"]
    best = None
    for t, (frame, a, _) in enumerate(steps):
        h = stock(frame)
        net = [h[i]-frame[12+i*3]//60 for i in F]
        s = t+1
        need = [7-s + 3*light[s:].count(i) for i in F]
        for u in F:
            if a == u:
                continue
            add = min(q[t], 10-h[u])
            w = tuple(net[i]+(add if i == u else 0) for i in F)
            lack = sum(max(0,-x) for x in w)
            rem = sum(max(0,need[i]-w[i]) for i in F)
            spare = sum(q[s:])-rem
            reason = f"第{s}天{a}号不灌也够用，改供{u}号实收{add}，扣水后余{w}。"
            prob = 0.
            if lack:
                score = -200-lack+t*.1
                why = f"第{s}天改供{u}号后仍缺{lack}，预计当天失败。"
            else:
                load = assess(w, q[s:], light[s:], True, old[s:]) if solvable else None
                if load is None:
                    score = -100 + t + min(0,spare)*3 + .1*add
                    why = reason+"余下供水条件冲突，预计七天内仍会断水。"
                else:
                    ctrl = 0
                    exact = False
                    if control and s < 7 and control["p"][9] == p[9]:
                        other = control["steps"][s][0]
                        target = stock(other)
                        distance = sum(abs(w[i]-target[i]) for i in F)
                        if control["p"][3+s:9] == p[3+s:9]:
                            exact = distance == 0
                            ctrl = .55*math.exp(-distance/2.2)
                    forced = s < 7 and any(w[i] < 1+3*(light[s]==i) for i in F)
                    m = 7-s
                    risk = .25*max(0,m-1) + 1.55*load - .18*forced
                    risk -= .055*min(8,spare) + ctrl
                    risk -= .10+.025*min(add, need[u]-net[u]) if u in thin else 0
                    risk += .07*(a in thin)
                    score = -risk
                    prob = min(.95, max(.07, .89*math.exp(-.78*risk)))
                    if forced and m == 2:
                        prob = .99
                        score = 5+t*.01
                    if exact or m <= 1 or not rem:
                        score = 10+t
                        prob = 1.
                    if exact:
                        why = reason+"与成功邻例次日存水、日历和余下来水一致，预测获胜。"
                    else:
                        verdict = "预计能撑满七天" if prob >= .5 else "预计仍有断水风险，较可能失败"
                        why = reason+f"各田余缺合计{rem}，后续来水{sum(q[s:])}，{verdict}。"
            if not solvable:
                why = "开局累计供给与开闸次数的必要条件冲突，判断无解。"+why
            if best is None or score > best[0]:
                best = (score, dict(t=t,u=u,solvable=solvable,prob=round(prob,3),why=why))
    return best[1]
