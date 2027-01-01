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

    posterior={s:counts[0] for s,counts in q.items()}
    return solve(posterior,look,peel),miss


def solve(posterior,look,peel,first=0):
    # A value is B * winning mass - weighted future errors on winning
    # branches. B exceeds the largest possible loss term, even before
    # we divide common factors out of the posterior.
    shift=(4*sum(posterior.values())).bit_length()
    B=1<<shift
    # A breakpoint (b,v,i) means: with b or more errors still allowed,
    # get value v with action i, until the next breakpoint.
    tables=[{4095:[(0,B,-1)]}]
    certain=[True]
    policy={}
    index={s:(0,w) for s,w in posterior.items()}
    work=0
    for t in range(11,first-1,-1):
        # Each group is one observation. A child is the conditional
        # planning problem after revealing the next thread.
        groups={}
        for s,(node,factor) in index.items():
            k=s[:t+look]
            children=groups.setdefault(k,{})
            children[node]=children.get(node,0)+factor
        index={}
        pool={}
        for k,children in groups.items():
            color=k[t]
            unit=0
            for weight in children.values():
                while weight:
                    unit,weight=weight,unit%weight
            # Prefixes with proportional weighted children and the same
            # current thread have identical decisions for every mask.
            tag=(color,tuple(sorted((j,w//unit) for j,w in children.items())))
            if tag not in pool:
                child=next(iter(children))
                fixed=len(children)==1 and certain[child]
                work+=sum(len(tables[j]) for j in children)*(1 if fixed else 2)
                if work>180000:
                    return policy
                if fixed:
                    # One possible suffix. Only the minimum cost matters.
                    result={}
                    for m,points in tables[child].items():
                        cost=points[0][0]
                        for n,i,a in peel(m,color):
                            b=cost+a
                            if b<=4 and (n not in result or b<result[n][0][0]):
                                result[n]=[(b,B-b,i)]
                else:
                    # Add step functions by their increments. Combining
                    # children before maximizing prevents seeing hidden colors.
                    merged={}
                    for j,weight in tag[1]:
                        for m,points in tables[j].items():
                            if m not in merged:
                                merged[m]=[0]*5
                            changes=merged[m]
                            prev=0
                            for b,w,i in points:
                                changes[b]+=weight*(w-prev)
                                prev=w
                    raw={}
                    for m,changes in merged.items():
                        opts=peel(m,color)
                        value=0
                        for b,diff in enumerate(changes):
                            if not diff:
                                continue
                            value+=diff
                            wins=(value+B-1)>>shift
                            for n,i,a in opts:
                                bound=b+a
                                if bound<=4:
                                    if n not in raw:
                                        raw[n]=[(0,-1)]*5
                                    w=value-wins*a
                                    if w>raw[n][bound][0]:
                                        raw[n][bound]=(w,i)
                    result={}
                    for m,choices in raw.items():
                        prev=0
                        points=[]
                        for b,(w,i) in enumerate(choices):
                            if w>prev:
                                points.append((b,w,i))
                                prev=w
                        result[m]=points
                pool[tag]=len(tables)
                tables.append(result)
                certain.append(fixed)
            node=pool[tag]
            index[k]=(node,unit)
            policy[t,k]=tables[node]
    return policy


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
    budget=4-(v>>12)
    action=None
    points=memory["policy"].get((t,prefix),{}).get(mask,())
    for b,w,i in points:
        if b<=budget:
            action=i
    why="按剩余容错和已揭线序选位。"
    if action is None:
        why="后备选择本步新增错格最少的线位。"
        action=min((i for i in range(12) if not mask>>i&1),
                   key=lambda i:(mismatch[i]&mask).bit_count())
    loss=(mismatch[action]&mask).bit_count()
    memory["past"]=prefix[:t+1]
    memory["state"]=v+(1<<action)+4096*loss
    return action,why+"本步新增错格"+str(loss)+"。"
