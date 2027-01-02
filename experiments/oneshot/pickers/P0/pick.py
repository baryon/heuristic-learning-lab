"""一次改动后的剩余工序按依赖和模式做静态工期分析。"""
import math
from functools import lru_cache

WORK = ("0","1","2","01","02","10","12","20","21","*")
OFFSET = (1,4,7,10,13,16,19,25,28,37)
REQ = ((),(),(),(),(0,1),(1,2),(2,3),(4,5),(5,6),(7,8))


def read(p, rgb):
    return tuple(WORK[d][rgb[k]//100:] for d,k in zip(p,OFFSET))


def move(q, u):
    # 只读这拍动作前的解锁条件。
    return tuple(w[1:] if w and w[0] in ("*",str(u))
                 and not any(q[k] for k in REQ[i]) else w
                 for i,w in enumerate(q))


def history(run, p):
    # 每个工序由报告号和当时该报告剩余工序数标识。
    q = [read(run["p"], rgb) for rgb,_,_ in run["steps"]]
    last = move(q[-1],run["steps"][-1][1])
    times = {}
    for t,(s,z) in enumerate(zip(q,q[1:] + [last])):
        for k,w in enumerate(s):
            if w != z[k] and p[k]==run["p"][k]:
                times[k,len(w)] = t
    return q,times


def bits(m):
    while m:
        b = m & -m
        yield b.bit_length()-1
        m ^= b


def demand(q):
    # 同前提且同模式的工序必然一起完成。直接使用传递闭包辨识前提。
    idx = {}
    modes, pred, members, done = [], [], [], []
    for k,w in enumerate(q):
        deps = 0
        for r in REQ[k]:
            deps |= done[r]
        for j,m in enumerate(w):
            key = (m,deps)
            if key not in idx:
                idx[key] = len(modes)
                modes.append(m)
                pred.append(deps)
                members.append([])
            g = idx[key]
            members[g].append((k,len(w)-j))
            deps |= 1<<g
        done.append(deps)
    return modes,pred,members


def windows(modes, pred, h):
    # e, f 分别为在工序之前、之后至少需要的拍数。
    n = len(modes)
    tasks = range(n)
    before = pred.copy()
    after = [0]*n
    for j in tasks:
        for i in bits(before[j]):
            after[i] |= 1<<j
    diff = [sum(1<<j for j,y in enumerate(modes)
                if x != y and x != "*" and y != "*")
            for x in modes]
    e = [0]*n
    f = [0]*n
    allmask = (1<<n)-1
    for _ in range(12):
        old = (before.copy(),after.copy(),diff.copy(),e.copy(),f.copy())
        for i in tasks:
            if before[i] & (1<<i):
                return None
            for j in bits(before[i]):
                before[i] |= before[j]
            for j in bits(after[i]):
                after[i] |= after[j]
        for i in tasks:
            for j in bits(before[i]):
                after[j] |= 1<<i
            for j in bits(after[i]):
                before[j] |= 1<<i
            if before[i] & after[i]:
                return None
        adj = [diff[i]|before[i]|after[i] for i in tasks]

        # 不相容图中团的每个顶点均要独占一拍。递推只涉及工序集合。
        @lru_cache(None)
        def width(mask):
            if not mask:
                return 0
            b = mask & -mask
            rest = mask ^ b
            nbr = adj[b.bit_length()-1] & rest
            w = 1 + width(nbr)
            if nbr==rest or w>=rest.bit_count():
                return w
            return max(w,width(rest))

        if width(allmask)>h:
            return None
        for i in tasks:
            e[i] = max(e[i],width(before[i]))
            f[i] = max(f[i],width(after[i]))
        if any(e[i]+f[i]>=h for i in tasks):
            return None

        def thresholds(x):
            return [(a,sum(1<<j for j in tasks if x[j]>=a))
                    for a in sorted(set(x)|{0})]
        front = thresholds(e)
        back = thresholds(f)
        # 只可能落在同一段时间内的工序彼此争用容量。
        for a,x in front:
            for b,y in back:
                slots = h-a-b
                inner = x & y
                if not inner or inner.bit_count()<slots:
                    continue
                size = width(inner)
                if size>slots:
                    return None
                if size==slots:
                    for i in bits(x^y):
                        if width(adj[i] & inner)==size:
                            if x & (1<<i):
                                e[i] = max(e[i], h-b)
                            else:
                                f[i] = max(f[i], h-a)
        if any(e[i]+f[i]>=h for i in tasks):
            return None

        @lru_cache(None)
        def span(mask,rev):
            return max((r+width(z&mask)
                        for r,z in (back if rev else front) if z&mask),default=0)
        for i in tasks:
            e[i] = max(e[i],span(before[i],False))
            f[i] = max(f[i],span(after[i],True))
            if e[i]+f[i]>=h:
                return None

        # 两道工序若共拍，双方的全部前置工作都得排在该拍以前。
        # 若严格先后，后者之前还必须为前者留一拍。
        equal = [1<<i for i in tasks]
        for i in tasks:
            bi = 1<<i
            for j in range(i):
                bj = 1<<j
                if (before[i]|after[i]) & bj:
                    continue
                left = before[i]|before[j]
                right = after[i]|after[j]
                same = not (diff[i]&bj) and (
                    max(e[i],e[j],span(left,False)) +
                    max(f[i],f[j],span(right,True)) < h)
                ij = (e[i]+1+f[j]<h and
                      span(left|bi,False)+f[j]<h and
                      span(right|bj,True)+e[i]<h)
                ji = (e[j]+1+f[i]<h and
                      span(left|bj,False)+f[i]<h and
                      span(right|bi,True)+e[j]<h)
                if not same:
                    diff[i] |= bj
                    diff[j] |= bi
                    if not (ij or ji):
                        return None
                    if not ij:
                        before[i] |= bj
                        after[j] |= bi
                    if not ji:
                        before[j] |= bi
                        after[i] |= bj
                if not ij:
                    before[i] |= before[j]
                    after[j] |= after[i]
                    e[i] = max(e[i],e[j])
                    f[j] = max(f[j],f[i])
                if not ji:
                    before[j] |= before[i]
                    after[i] |= after[j]
                    e[j] = max(e[i],e[j])
                    f[i] = max(f[i],f[j])
                if not (ij or ji):
                    equal[i] |= bj
                    equal[j] |= bi
                    for k in bits(diff[i]|diff[j]):
                        diff[k] |= bi|bj
                    diff[i] |= diff[j]
                    diff[j] |= diff[i]
        width.cache_clear()
        span.cache_clear()
        if old==(before,after,diff,e,f):
            break
    return before, [diff[i]|before[i]|after[i] for i in tasks],equal,e,f


def preference(m,p,g,analysis,h,hist):
    # 对必须推迟的工序估计竞争风险。只用工序静态属性和实测合批记录。
    before, conflict, equal, e, f = analysis
    n = len(m)
    tasks = range(n)
    if n<=h:
        return 1.0, n-h
    live = [i for i in tasks if m[i]!="*" or
            not any(m[j]!="*" and p[i]==p[j] for j in tasks)]
    need = len(live)-h
    if need<=0:
        return 1.0, need
    observed = [[{row[k] for k in v if k in row} for v in g] for row in hist]
    # 分越高，表示一旦就绪越容易与别的工序争抢批次。
    weight = [1.8*(len(v)-1)+1.04*sum(r==1 for k,r in v)
              -.33*(int(m[i]) if m[i]!="*" else 0) for i,v in enumerate(g)]
    possible = [[j for j in tasks if i!=j and
                 not conflict[i]&(1<<j)] for i in tasks]
    crowd = []
    for i in tasks:
        crowd.append(sum(len(g[j])*(.88 if equal[i]&(1<<j) else .3)
                         for j in possible[i] if m[j]!="*"))

    # 如果时间窗要求 i 赶在 j 前面，而 j 更容易被提前处理，
    # 这就是一个可能再次丢失合批的竞争点。
    risk = [0.0]*n
    for j in tasks:
        if m[j]=="*":
            continue
        for i in bits(before[j] & ~p[j]):
            if m[i] in ("*",m[j]):
                continue
            prior = p[j] & ~p[i]
            if not prior:
                exposure = 1.
            elif p[i] & ~p[j]:
                exposure = .44
            else:
                exposure = .22
            gap = weight[j]-weight[i] + 1.25*(crowd[j]-crowd[i])
            if not p[j] and not p[i]:
                exposure = 1.12
            for row in observed:
                if row[i] and row[j]:
                    if max(row[j])<min(row[i]):
                        gap += 1.0
                        exposure = max(exposure,.73)
                    elif max(row[i])<min(row[j]):
                        gap -= .76
                        if prior:
                            exposure *= .76
            danger = exposure / (1+math.exp(1.65-1.8*gap))
            if not prior and weight[j]>weight[i] and not crowd[i]:
                danger = max(danger,.77)
            risk[j] = max(risk[j],min(.96,danger))
    # 尚需的额外合批，按历史支持度和释放条件的接近程度估计。
    pairs = []
    for i in live:
        for j in live:
            if j>=i or conflict[i]&(1<<j):
                continue
            compulsory = bool(equal[i]&(1<<j))
            pr = .52 if compulsory else .43
            if m[i]=="*" or m[j]=="*":
                pr = .86
            elif not (p[i] & ~p[j]) or not (p[j] & ~p[i]):
                pr += .06
            for row in observed:
                if row[i] and row[j]:
                    if row[i] & row[j]:
                        pr += (1.-pr)*.6
                    else:
                        pr *= .67
            if compulsory:
                pr = .82 + .16*pr
            pairs.append((pr,i,j))
    # 一组有 k 道工序的合批只节省 k-1 拍。
    comp = [1<<i for i in tasks]
    gain = [1.]+[0.]*need
    for pr,i,j in sorted(pairs,reverse=True):
        if comp[i]==comp[j]:
            continue
        if any(conflict[k]&comp[j] for k in bits(comp[i])):
            continue
        group = comp[i]|comp[j]
        for k in bits(group):
            comp[k] = group
        for w in range(need,0,-1):
            gain[w] = gain[w]*(1 if w==need else 1-pr)+gain[w-1]*pr
        gain[0] *= 1.-pr
    preserved = math.prod(1-x for x in risk)
    return .025+.94*(preserved**.75)*(.21+.79*gain[-1]),need


def pick(case):
    fail = case["failed"]
    p = fail["p"]
    obs, oldtimes = history(fail,p)
    hist = [oldtimes]
    ctrl = {}
    if case["control"] is not None:
        seen, timing = history(case["control"],p)
        hist.append(timing)
        ctrl = {s:len(seen)-i for i,s in enumerate(seen)}
    evidence = []
    reserve = []
    possible = windows(*demand(obs[1])[:2],9) is not None
    for t,(rgb,a,_) in enumerate(fail["steps"]):
        q = obs[t]
        h = rgb[2]//20-1
        for u in range(case["n"]):
            if u==a:
                continue
            z = move(q,u)
            hits = [k for k in range(10) if z[k]!=q[k]]
            if not hits or z==obs[min(t+1,len(obs)-1)]:
                continue
            m,b,g = demand(z)
            reserve.append((h-len(m),len(hits),t,u,hits))
            bounds = windows(m,b,h)
            if bounds is None:
                continue
            possible = True
            score,need = preference(m,b,g,bounds,h,hist)
            match = ctrl.get(z,100)<=h
            if match:
                score = 1.
            merged = []
            for group in g:
                if len(group)>1:
                    merged.append("、".join(str(k) for k,r in group))
            batch = ""
            if merged:
                batch = merged[0]+"号有工序可同步。"
            else:
                for i,mask in enumerate(bounds[2]):
                    if mask!=(1<<i):
                        batch = "要赢，"+"、".join(str(g[j][0][0]) for j in bits(mask))+"号须共拍。"
                        break
            evidence.append((score,t,u,hits,need,match,batch))
    if evidence:
        score,t,u,hits,need,match,batch = max(evidence)
        if match:
            reason = "余下工序与成功邻例的一帧一致，时间足够，预计能交齐。"
        elif need<=0:
            reason = batch+f"按同步前提合并，剩余至多{9-t+need}批，余{9-t}拍，预计能交齐。"
        else:
            forecast = "预计能交齐" if score>=.5 else "仍有较大超时风险"
            reason = batch+f"按同步前提合并后还要靠合批省至少{need}拍，{forecast}。"
    else:
        score = 0.
        if reserve:
            _,_,t,u,hits = max(reserve)
        else:
            t,u,hits = 0,(fail["steps"][0][1]+1)%3,[]
        reason = ("各首批都违反依赖或容量下界，预计十拍无法交齐。" if not possible
                  else "开局未排除可解，但所有有效单改都挤不进剩余时间，预计仍超时。")
    ids = "、".join(map(str,hits))
    lead = f"模式{u}本拍可推进第{ids}号报告。" if hits else f"模式{u}无法增加进度。"
    return dict(t=t,u=u,prob=round(score,4),solvable=possible,why=lead+reason)
