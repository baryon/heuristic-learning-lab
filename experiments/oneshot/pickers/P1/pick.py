import math

WORDS = ("0","1","2","01","02","10","12","20","21","*")
PRE = ((),(),(),(),(0,1),(1,2),(2,3),(4,5),(5,6),(7,8))
GREEN = (1,4,7,10,13,16,19,25,28,37)
REFLECT = (3,2,1,0,6,5,4,8,7)
BITS = tuple(1 << i for i in range(20))


def _frame(p, rgb):
    return tuple(WORDS[k][rgb[g] // 100:] for k,g in zip(p,GREEN))


def _single(r, u):
    # Only the changed batch. Dependencies use the unmodified picture.
    a = str(u)
    hit = [i for i,x in enumerate(r) if x and x[0] in (a,'*')
           and not any(r[k] for k in PRE[i])]
    after = list(r)
    for i in hit:
        after[i] = r[i][1:]
    return tuple(after), hit


def _observed(case):
    # Key excludes the root, whose serial cost is independent of mode.
    bank = {}
    observed = []
    for key in ('failed','control'):
        obj = case[key]
        if not obj:
            continue
        win = key == 'control'
        frames = [_frame(obj['p'], s[0]) for s in obj['steps']]
        if not win:
            observed = frames
        extra,exact = 0,True
        if not win:
            last,_ = _single(frames[-1],obj['steps'][-1][1])
            g = _graph(last)
            extra = max(g[4],default=-1)+1
            if g[-1]>extra:
                # Every fixed mode needs at least the maximum number
                # of its occurrences on a chain, disjoint from others.
                lower = 0
                for a in '012':
                    cnt=[]
                    for i,c in enumerate(g[0]):
                        cnt.append((c==a)+max((cnt[j] for j in g[2][i]),default=0))
                    lower += max(cnt,default=0)
                extra = max(extra,lower)
            exact = (g[-1]==extra)
        for t,r in enumerate(frames):
            cost = len(frames)-t+extra-len(r[-1])
            if not any(r[:-1]):
                continue
            for src in (r[:-1], tuple(r[i] for i in REFLECT)):
                # Report 9 waits for all, including 7 and 8.
                if src not in bank or win:
                    bank[src] = cost,exact
    return observed,bank


def _trim(r,bank):
    # Use a measured suffix only if every dropped job must precede
    # every job in it. Otherwise its batches might interleave.
    x = r[:-1]
    root = len(r[-1])
    active = [k for k,w in enumerate(x) if w]
    ancestors = []
    for i in range(9):
        a = 0
        for j in PRE[i]:
            a |= ancestors[j] | BITS[j]
        ancestors.append(a)
    for k,i in enumerate(active):
        if k:
            earlier = sum(BITS[j] for j in active[:k])
            if any(earlier & ~ancestors[j] for j in active[k:]):
                continue
        suffix = ('',)*i + x[i:]
        known = bank.get(suffix)
        if known:
            cost,exact = known
            return x[:i]+('',)*(10-i), root+cost, exact, True
    return x+('',), root, True, False


def _graph(r):
    # Operation precedence closure, with a separate count of batches
    # sufficient under any non-idling choice with maximum occupancy.
    ch,finish,parents,anc,early = [],[],[],[],[]
    end = [-1]*10
    same_release = {}
    group = []
    for i,w in enumerate(r):
        prev = [end[j] for j in PRE[i] if end[j]>=0]
        for pos,c in enumerate(w):
            a = 0
            for j in prev:
                a |= anc[j] | BITS[j]
            anc.append(a)
            parents.append(tuple(prev))
            early.append(max((early[j] for j in prev),default=-1)+1)
            end[i] = len(ch)
            prev = [end[i]]
            ch.append(c)
            finish.append(int(pos==len(w)-1))
            # Equal sets of predecessor batches imply common release.
            release = frozenset(group[j] for j in parents[-1])
            entries = same_release.setdefault(release,{})
            group.append(entries.setdefault(c,len(ch)-1))
    upper = sum(max(1,len(d)-('*' in d)) for d in same_release.values())
    return ch,finish,parents,anc,early,upper


def _bounds(g,h):
    """Unary time windows and binary compatibility, no joint assignment."""
    ch,_,parents,anc,early,_ = g
    n = len(ch)
    if h<=0 or max(early)>=h:
        return None
    late = [h-1]*n
    for i in reversed(range(n)):
        for k in parents[i]:
            late[k] = min(late[k],late[i]-1)
    if min(late)<0:
        return None
    # Each bit is an individual operation/time possibility.
    full = (1<<h)-1
    masks = [full<<(i*h) for i in range(n)]
    rows = [0]*(n*h)
    for i in range(n):
        ai = anc[i]
        for t in range(early[i],late[i]+1):
            if ch[i]=='*' and not ai and t:
                continue
            k = i*h+t
            b = 1<<k
            for j in range(n):
                if i==j:
                    continue
                lo,hi = early[j],late[j]
                if ai & BITS[j]:
                    hi = min(hi,t-1)
                elif anc[j] & BITS[i]:
                    lo = max(lo,t+1)
                else:
                    if not (ai & ~anc[j]) and (ch[i]=='*' or ch[i]==ch[j]):
                        lo=max(lo,t)
                    if not (anc[j] & ~ai) and (ch[j]=='*' or ch[i]==ch[j]):
                        hi=min(hi,t)
                if lo<=hi:
                    v = ((1<<(hi+1))-(1<<lo))
                    if ch[i]!=ch[j] and '*' not in (ch[i],ch[j]):
                        v &= ~(1<<t)
                    b |= v << (j*h)
            rows[k]=b
    # Pair consistency: every allowed pair needs support separately
    # from each third operation. Never branch or select a time.
    for iteration in range(10):
        changed=False
        for mask in masks:
            cache={0:0}
            for s,b in enumerate(rows):
                if not b:
                    continue
                k = mask & b
                via = cache.get(k)
                if via is None:
                    via = 0
                    m = k
                    while m:
                        bit=m & -m
                        via |= rows[bit.bit_length()-1]
                        m ^= bit
                    cache[k]=via
                new=b & via
                if new!=b:
                    rows[s]=new
                    changed=True
        # A pending wildcard or operation of this same mode cannot
        # wait past a batch that is later than all its parents.
        for s,b in enumerate(rows):
            if not b:
                continue
            i,t=divmod(s,h)
            high=full ^ ((1<<(t+1))-1)
            for j in range(n):
                if (ch[j]=='*' or ch[i]==ch[j]) and b & (high<<(h*j)):
                    if not any(b & (((high | (1<<t)))<<(h*k)) for k in parents[j]):
                        b &= ~(high<<(h*j))
            if b!=rows[s]:
                rows[s]=b
                changed=True
        if any(not any(rows[z:z+h]) for z in range(0,n*h,h)):
            return None
        if not changed:
            break
    # Aggregate allowed relative orders. No sequence is constructed.
    prior = [[0]*n for _ in range(n)]
    together = [[0]*n for _ in range(n)]
    width = []
    for i in range(n):
        width.append(sum(bool(b) for b in rows[i*h:(i+1)*h]))
        for t,b in enumerate(rows[i*h:(i+1)*h]):
            if not b:
                continue
            for j in range(n):
                v = (b>>(j*h)) & full
                prior[i][j] += (v>>(t+1)).bit_count()
                together[i][j] += (v>>t)&1
    return prior,together,width


def _risk(g, b, h):
    """Compare required order with competition for batches.
    All statistics are over pairs in the same static constraint graph.
    """
    ch,fin,parents,anc,early,upper = g
    before,eq,width = b
    n=len(ch)
    fixed=[i for i,c in enumerate(ch) if c!='*']
    # Concurrent fixed operations with no supported strict order are
    # a single potential batch for the purpose of counting conflicts.
    reps=[]
    for i in fixed:
        if not any(ch[i]==ch[j] and not (before[i][j] or before[j][i]) for j in reps):
            reps.append(i)
    def release(j,i):
        # The prerequisites of j have to be earlier than i for
        # j to compete against it. Zero means no possible competition.
        strength=1.
        for p in parents[j]:
            if not before[p][i]:
                return 0.
            if before[i][p] or eq[p][i]:
                a=before[p][i]
                strength=min(strength,a/(a+before[i][p]+eq[p][i]))
        return strength
    # Smooth urgency proxy, only for pressure on admissible orders.
    def weight(k):
        return 1.+.21*fin[k]-.048*int(ch[k])
    strongest=0.
    breach=None
    risks=[]
    for i in reps:
        own = [k for k in fixed if eq[i][k] and ch[k]==ch[i]]
        certain = sum(weight(k) for k in own if not (before[i][k] or before[k][i]))
        possible = sum(weight(k) for k in own)
        worst=0.
        for j in fixed:
            if ch[i]==ch[j] or not before[i][j] or anc[j]&BITS[i]:
                continue
            live=release(j,i)
            if not live:
                continue
            forced = not before[j][i]
            rival=0.
            for k in fixed:
                if ch[k]!=ch[j]:
                    continue
                if k==j or (not before[k][i] and release(k,i)==1.) or (
                        not (before[k][j] or before[j][k]) and
                        not (anc[k] & ~anc[j])):
                    rival+=weight(k)
            if rival <= certain+.001:
                continue
            # Even with every compatible ally, would i have to
            # displace a larger or more attractive ready group?
            if rival>possible+.001:
                pressure = 1.
            else:
                pressure = .21+.33*min(1.,(rival-certain)/(possible-certain))
            if not forced:
                pressure *= .15 * before[i][j]/(before[i][j]+before[j][i])
            if live<1.:
                pressure *= .65*live
            if pressure>strongest:
                strongest,breach=pressure,(i,j)
            worst=max(worst,pressure)
        risks.append(worst)
    # A wildcard alone cannot consume a batch in the presence of
    # ready fixed work, since it could be included alongside it.
    for i,c in enumerate(ch):
        if c!='*' or any(eq[i][k] for k in fixed):
            continue
        if any(before[i][k] and not before[k][i] and release(k,i)==1.
               for k in fixed):
            risks.append(1.)
            if strongest<1.:
                strongest,breach=1.,None
    # The more alignments remain to be earned the less forgiving
    # alternative orders become. Wide windows soften that discount.
    need=max(0,upper-h)
    flexibility=sum(math.log2(v) for v in width)/n
    fragility = (.25*need+.027*len(reps))/(1+.49*flexibility)
    if not flexibility and not strongest:
        fragility*=.11
    risk = 3.8*strongest+1.48*(sum(risks)-strongest)+fragility
    return risk,strongest,breach


def pick(case):
    frames,bank=_observed(case)
    options=[]
    fallback=[]
    solvable=False
    for t,(r,step) in enumerate(zip(frames,case['failed']['steps'])):
        seen=set()
        for u in range(case['n']):
            if step[1]==u:
                continue
            x,hit=_single(r,u)
            if not hit or x in seen:
                continue
            seen.add(x)
            # Set aside the terminal job. Its entire word is serial.
            h=9-t-len(x[-1])
            base=x[:-1]+('',)
            g=_graph(base)
            debt=max(g[4],default=-1)+1-h
            alt=(debt+.16*(g[-1]-h),-len(hit),-t,u,hit)
            fallback.append((1,alt))
            if h<0:
                continue
            # This test ignores all future policy preferences. Any
            # solution has some first disagreement with the failed run.
            b=_bounds(g,h) if g[0] else True
            if not b:
                continue
            solvable=True
            fallback[-1]=(0,alt)
            rest,tail,exact,matched=_trim(x,bank)
            if matched:
                h=9-t-tail
                if h<0:
                    continue
                g=_graph(rest)
                b=_bounds(g,h) if g[0] else True
                if not b:
                    continue
            extra=max(g[-1]-h,0)
            if not extra:
                risk,strongest,breach=0.,0.,None
            else:
                risk,strongest,breach=_risk(g,b,h)
            if breach:
                owner=[i for i,w in enumerate(rest) for _ in w]
                breach=tuple(owner[k] for k in breach)
            if not exact:
                risk+=.68
            if not extra and exact:
                prob=1.
            else:
                prob=max(.01,min(.96,math.exp(-risk)))
            options.append((risk,-t,u,hit,tail,extra,prob,strongest,matched,exact,breach))
    if options:
        risk,nt,u,hit,tail,extra,prob,strongest,matched,exact,breach=min(options)
        t=-nt
        reserve=('已知后段' if matched else '末单')+('占' if exact else '至少占')+str(tail)+'拍'
        if prob==1.:
            detail='扣除必然合批后，剩余工序按保守批数也能排下，预计十拍内交齐。'
        elif strongest>.95 and breach:
            i,j=breach
            detail=f'按期交齐需要{i}号的一道工序先于{j}号的竞争工序，后者更易被抢先处理，预计仍会超时。'
        elif strongest>.95:
            detail='窗口要求通配工序单独占拍，接手后更可能与已就绪工序合批，预计仍会超时。'
        elif extra:
            detail='按保守批数还需再合并省出'+str(extra)+'拍，'+('预计能按时交齐。' if prob>=.5 else '担心抢先交付拆散合批，预计仍会超时。')
        else:
            detail='后段耗时只有下界，预计'+('能交齐。' if prob>=.5 else '仍会超时。')
        reason=reserve+'。'+detail
    else:
        if fallback:
            _,(_,_,nt,u,hit)=min(fallback)
            t=-nt
        else:
            t,u,hit=0,(case['failed']['steps'][0][1]+1)%case['n'],[]
        prob=0.
        reason=('放开后续选法时尚有窗口，但按原策略留下的后段耗时过长，预计单改仍超时。' if solvable
                else '保留末单时间后，所有有效首次偏离都违反工序时间窗，预计开局无解，仍会超时。')
    ids='、'.join(str(i) for i in hit)
    why=('本拍推进'+ids+'号。' if ids else '本拍没有新增进度。')+reason
    return dict(t=t,u=u,prob=round(prob,3),solvable=solvable,why=why)
