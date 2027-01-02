import math

_FIELDS = range(3)
_HOT = (0,0,1,2,2,1,0,1,2,1)


def _slots(amount, caps):
    """覆盖某个水量下界所需的最小次数下界。"""
    if amount <= 0:
        return 0
    for count, value in enumerate(sorted(caps, reverse=True), 1):
        amount -= value
        if amount <= 0:
            return count
    return 30


def _capacity(w, q, sun, demand, fixed):
    # demand[i][b] 是剩余日历中前 b 日的该田总需水。
    # 每条边的上限或排除证据仅使用总量和容量不等式。
    n = len(q)
    cap = [[0]*n for i in _FIELDS]
    weight = [[0.0]*n for i in _FIELDS]
    for j in range(n):
        before = [demand[i][j] for i in _FIELDS]
        prior = q[:j]
        low = [max(0, w[i]-before[i]) for i in _FIELDS]
        for i in _FIELDS:
            if before[i] > w[i]:
                k = _slots(before[i] - w[i], prior)
                # 若曾溢流，最后一次满槽以后最多花掉 before[i]。
                low[i] = max(0, min(10,w[i]+sum(sorted(prior)[:k]))-before[i])
        for i in _FIELDS:
            # 当日仅 i 得水，其余田在此日前必须已筹齐当日需求。
            need = [max(0, demand[h][j+1]-w[h]-(q[j] if h == i else 0))
                    for h in _FIELDS]
            need[i] = max(need[i],before[i]-w[i])
            if fixed and sun[j] != i and low[i]:
                # 阴田手头至少有 L 时，日照田须有超过 4L 才能让出闸。
                f = sun[j]
                threshold = 4*low[i]+1
                if threshold > (10 if not j else 10-(4 if sun[j-1]==f else 1)):
                    continue
                need[f] = max(need[f], before[f]+threshold-w[f])
            if sum(need)>sum(prior) or sum(_slots(x,prior) for x in need)>j:
                continue
            if sum(need)>sum(max(min(v,x) for x in need) for v in prior):
                continue
            cap[i][j] = min(q[j],10-low[i])
            if sun[j] == i:
                value = .87 if low[i] <= 4 else .61
            elif low[i]:
                value = .73 if j==0 else (.24 if low[i]==1 else .07)
            else:
                value = .87 if before[i] == w[i] else .30
            # 对尚无早期缺口、在这里第一次缺水的田，机会权重较高。
            if before[i] <= w[i] < demand[i][j+1]:
                value = .96
            weight[i][j] = value
    return cap, weight


def _budget(w,cap,demand,start):
    # 对每个截止日期和每组田求可用来水的总上界。单日贡献不能超过
    # 田的净缺口、从该日至截止日的总需水或可入槽量。
    m = len(cap[0])
    tight = [row[:] for row in cap]
    for b in range(1,m+1):
        deficit = [max(0,demand[i][b]-w[i]) for i in _FIELDS]
        for f in ((0,1,2),(0,1),(0,2),(1,2),(0,),(1,),(2,)):
            need = sum(deficit[i] for i in f)
            if not need:
                continue
            quality = [[min(deficit[i],cap[i][j],demand[i][b]-demand[i][j])
                        if i in f else 0 for i in _FIELDS] for j in range(b)]
            cols = [max(row) for row in quality]
            spare = sum(cols)-need
            if spare < 0:
                ids = "、".join(map(str,f))
                return f"截至第{start+b}天，{ids}号田至少需补{need}，可用来水至多{sum(cols)}",cap
            for j in range(b):
                for i in _FIELDS:
                    if cols[j]-quality[j][i] > spare:
                        tight[i][j] = 0
    if any(not any(tight[i][j] for i in _FIELDS) for j in range(m)):
        return "各田补水期限或优先条件互相冲突",cap
    return "",tight


def _groups(q):
    # 只取连续时间窗、窗口内大水日、单日的补集。
    n = len(q)
    g = set()
    for a in range(n):
        g.add(tuple(j for j in range(n) if j!=a))
        for b in range(a+1,n+1):
            for level in q[a:b]:
                g.add(tuple(j for j in range(a,b) if q[j]>=level))
    g.discard(())
    return sorted(g,key=lambda x:(-len(x),x))


def _check(w, q, sun, start, fixed):
    """返回不可行证据和连续的机会稀缺度。只看日历和一张开局画面。"""
    m = len(q)
    if not m:
        return "", 0.
    demand = [[b+3*sun[:b].count(i) for b in range(m+1)] for i in _FIELDS]
    # 充分条件。累计需求超过现存水的田才有可能欠水。若每日最多
    # 只有一块这样的田，且最大可能欠水不多于来水，就不依赖预留。
    if fixed and all(sum(demand[i][j+1]>w[i] for i in _FIELDS)<=1
                     and all(min(demand[i][j+1]-w[i],demand[i][j+1]-demand[i][j])<=q[j]
                             for i in _FIELDS) for j in range(m)):
        return "",-1.
    cap, weight = _capacity(w,q,sun,demand,fixed)
    error,cap = _budget(w,cap,demand,start)
    if error:
        return error,0.
    rows = [[] for i in _FIELDS]
    loss = 0.
    for i in _FIELDS:
        shortage = 0.
        for a in range(m):
            reserve = w[i] if not a else 10-(4 if sun[a-1]==i else 1)
            for b in range(a+1,m+1):
                req = demand[i][b]-demand[i][a]-reserve
                if req<=0:
                    continue
                by_day = [min(cap[i][j],demand[i][b]-demand[i][j]) if a<=j<b else 0
                          for j in range(m)]
                gross = sum(by_day)
                if gross < req:
                    return f"第{start+a+1}至{start+b}天{i}田至少需补{req}，可用量至多{gross}", 0.
                rows[i].append((req,by_day,gross))
                useful = sum(v*z for v,z in zip(by_day,weight[i]))
                missing = max(0., req-useful)/max(req,2)
                stress = missing + .27*req/gross
                shortage = max(shortage,stress)
        loss += shortage
    # 任意给定的一组来水日 G，每块田即使独占组外资源仍有剩余需求。
    # 对这些需求按单位水、整次闸和大流量日分别计费。
    dependency = 0.
    for g in _groups(q):
        k = [0,0,0]
        r = [0,0,0]
        for i in _FIELDS:
            for req,values,total in rows[i]:
                inside = [values[j] for j in g]
                rem = req-total+sum(inside)
                if rem>0:
                    r[i] = max(r[i],rem)
                    k[i] = max(k[i],_slots(rem,inside))
        if not any(k):
            continue
        dates = "、".join(str(start+j+1) for j in g)
        if sum(k)>len(g):
            return f"第{dates}天至少需开闸{sum(k)}次，只有{len(g)}次",0.
        upper = sum(max(min(r[i],cap[i][j]) for i in _FIELDS) for j in g)
        if sum(r)>upper:
            return f"第{dates}天至少需补{sum(r)}，有效来水至多{upper}",0.
        slack = len(g)-sum(k)
        for level in set(q[j] for j in g):
            if level==max(q[j] for j in g):
                continue
            fee = 0
            for i in _FIELDS:
                if r[i]:
                    cs = [cap[i][j] for j in g]
                    cheap = sorted((min(v,level) for v in cs),reverse=True)
                    excess = r[i]-sum(cheap[:k[i]+slack])
                    fee += _slots(excess,[max(0,v-level) for v in cs])
            if fee>sum(q[j]>level for j in g):
                return f"第{dates}天超过{level}单位的大水日不足以兼顾各田",0.
        if slack==0:
            tension = 0.
            for i in _FIELDS:
                if k[i]:
                    quality = sorted((weight[i][j] for j in g if cap[i][j]),reverse=True)
                    tension += k[i]-sum(quality[:k[i]])
            dependency = max(dependency,tension)
    risk = .68*loss + .85*dependency
    return "", risk


def _control(case,t,w,q,h):
    other = case["control"]
    if not other or t+1>=len(other["steps"]):
        return 0.
    rgb = other["steps"][t+1][0]
    if rgb[11]//25 != h or any(rgb[22+3*j]//20!=q[j] for j in range(t+1,7)):
        return 0.
    err = sum(abs(w[i]-rgb[2+3*i]//25) for i in _FIELDS)
    return 1. if not err else .6/(1+err)


def pick(case):
    steps = case["failed"]["steps"]
    p = case["failed"]["p"]
    h = p[9]
    q = [v+1 for v in p[3:9]]+[4]
    sun = [_HOT[(h+j)%10] for j in range(7)]
    root,_ = _check(p[:3],q,sun,0,False)
    # 观测到的失败日用于打破近似平手。
    image,orig,_ = steps[-1]
    debt = [max(0,image[12+3*i]//60-image[2+3*i]//25-
                (q[len(steps)-1] if orig==i else 0)) for i in _FIELDS]
    f = max(_FIELDS,key=lambda i:debt[i])
    symptom = f"原第{len(steps)}天{f}号田差{debt[f]}。"
    candidates = []
    for t,(rgb,a,_) in enumerate(steps):
        w = [rgb[2+3*i]//25 for i in _FIELDS]
        d = [rgb[12+3*i]//60 for i in _FIELDS]
        for u in _FIELDS:
            if u==a:
                continue
            # 仅评价该真实决策点的一次即时改动。
            add = min(10-w[u],q[t])
            new = [w[i]-d[i]+(add if i==u else 0) for i in _FIELDS]
            if min(new)<0:
                reason = "改闸当天仍会断水"
                rank = -3.+.1*min(new)+.01*t
                prob = 0.
            else:
                reason,risk = _check(new,q[t+1:],sun[t+1:],t+1,True)
                if reason:
                    rank = -2.+.07*t+.025*min(add,debt[u])
                    prob = 0.
                else:
                    guaranteed = risk<0
                    match = _control(case,t,new,q,h)
                    left = 6-t
                    spare = sum(new)+sum(q[t+1:])-6*left
                    risk += .13*max(0,left-1)+.035*max(0,5-spare)
                    risk -= .06*min(add,debt[u])+.8*match
                    if guaranteed or left<=1 or match==1.:
                        rank,prob = 16.+.01*t,1.
                    else:
                        rank = 12.-risk
                        prob = round(1/(1+math.exp(1.5*(risk-2.3))),3)
            if root:
                prob=0.
                why = f"开局受限，{root}。第{t+1}天改给{u}田仍预计断水。"
            elif reason:
                why = f"第{t+1}天改给{u}田，{reason}。预计仍败，开局约束未排除其他方案。"
            else:
                why = (symptom+f"第{t+1}天改给{u}号田实收{add}，当天扣需后余{new}。"
                       f"余下{left}天共需{6*left}，库存加来水{6*left+spare}，未见补水期限冲突。"
                       +("预计可过七天。" if prob>=.5 else "仍有错配风险，预计断水。"))
            candidates.append((rank, t, u, prob, why))
    _,t,u,prob,why = max(candidates)
    return dict(t=t,u=u,prob=prob,solvable=not bool(root),why=why)
