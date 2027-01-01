# Numbers 0..11 name the lines. A set of already used lines is a 12-bit mask.
# Every crossing is charged exactly once, when its second line is placed.
def plan(rows,known):
    lines=rows+list(zip(*rows))
    miss=[]
    for f in range(4):
        miss.append([sum(1<<(j+(6 if i<6 else 0))
                         for j,u in enumerate(line) if u!=f)
                     for i,line in enumerate(lines)])

    # Exchangeable lines are always consumed in ascending index order.
    # This divides the multiplicities of ALL possible sequences by the same factor.
    top=[sum(1<<j for j in range(i,6*(1+i//6)) if lines[i]==lines[j])
         for i in range(12)]
    cache={}
    def peel(mask,f):
        key=mask*4+f
        if key not in cache:
            cache[key]=[(mask^(1<<i),i,(u&mask).bit_count())
                        for i,u in enumerate(miss[f]) if mask&top[i]==1<<i]
        return cache[key]

    # Enumerate supplies compatible with the sample. Their posterior masses
    # are proportional to the counts of exact weaving orders.
    look=len(known)
    q={():{4095:1}}
    for t in range(11,-1,-1):
        z={}
        for s,d in q.items():
            choices=([known[t]] if t<look else
                     [f for f in range(4) if s.count(f)+known.count(f)<3])
            for f in choices:
                res={}
                for m,w in d.items():
                    for n,i,a in peel(m,f):
                        if a==0:
                            res[n]=res.get(n,0)+w
                if res:
                    z[(f,)+s]=res
        q=z

    total=sum(d[0] for d in q.values())
    bonus=36*total+1
    best={}
    lower=0
    work=0
    # Prefixes that lack the same colours have identical error bounds.
    limits={}
    def prune(res,act,used,t):
        absent=tuple(f for f in range(4) if f not in used)
        if t>=7 and not absent:
            # At least one row and one column, hence at least six crossings.
            return
        if absent not in limits:
            bad=[sum(1<<(j+6) for j,f in enumerate(row) if f in absent)
                 for row in rows]
            limits[absent]=(bad,{})
        bad,bounds=limits[absent]
        for p in tuple(res):
            n=p&4095
            if n not in bounds:
                # Only crossings between two consumed lines have been charged.
                # If the target colour has not appeared yet they MUST be wrong.
                lo=sum((bad[i]&n).bit_count() for i in range(6) if n>>i&1) if absent else 0
                hi=(n&63).bit_count()*(n>>6).bit_count()
                bounds[n]=(lo,hi)
            lo,hi=bounds[n]
            if not lo<=p>>12<=hi:
                del res[p]
                del act[p]

    # For each error cap, maximize the probability of meeting it and then
    # the expected score on those branches. The high bits store errors so far.
    for cap in (0,1,2,4):
        z={s:{4095+4096*e:d[0]*(bonus-e) for e in range(cap+1)}
           for s,d in q.items()}
        policy={}
        for t in range(11,-1,-1):
            # Sum over possible next reveals BEFORE maximizing: actions at t
            # must be identical on all supplies sharing the observed prefix.
            groups={}
            for s,d in z.items():
                k=s[:t+look]
                if k not in groups:
                    groups[k]=d
                else:
                    for v,w in d.items():
                        groups[k][v]=groups[k].get(v,0)+w
            z={}
            for k,d in groups.items():
                work+=len(d)
                if cap and work>220000:
                    return best,miss
                res={}
                act={}
                for v,w in d.items():
                    m=v&4095
                    for n,i,a in peel(m,k[t]):
                        p=v-m+n-4096*a
                        if p>=0 and w>res.get(p,0):
                            res[p]=w
                            act[p]=i
                if cap:
                    prune(res,act,k[:t],t)
                z[k]=res
                policy[t,k]=act
        best=policy
        if cap==0:
            # Every supply which misses perfection costs at least one point.
            lower=total-z[known][0]//bonus
        if z[known][0]==total*bonus-lower:
            break
    return best,miss


memory={}
def decide(rgb):
    palette=(246,30,255,146)
    def pixel(x,y):
        return rgb[3*(46*y+x)]
    t=next(i for i in range(12) if pixel(5+3*i,28)==233)
    visible=tuple(palette.index(pixel(5+3*i,25)) for i in range(t,12)
                  if pixel(5+3*i,25) in palette)
    if t==0:
        rows=[[palette.index(pixel(3+3*j,4+3*i)) for j in range(6)] for i in range(6)]
        policy,miss=plan(rows,visible)
        memory.update(policy=policy,miss=miss,past=(),state=0)
    prefix=memory["past"]+visible
    v=memory["state"]
    mask=v&4095
    mismatch=memory["miss"][visible[0]]
    action=memory["policy"][t,prefix].get(v)
    if action is None:
        action=min((i for i in range(12) if not mask>>i&1),
                   key=lambda i:(mismatch[i]&mask).bit_count())
    loss=(mismatch[action]&mask).bit_count()
    memory["past"]=prefix[:t+1]
    memory["state"]=v+(1<<action)+4096*loss
    return action,"按样布逆推供线，再依已揭示的前缀决策。本步新增错格"+str(loss)+"。"
