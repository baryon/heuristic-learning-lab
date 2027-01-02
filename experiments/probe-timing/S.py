"""T41 policy. The frozen program changes its local model, never its source."""
CONFIRM = 2
EXTEND = True
D = [j//7-j%7+6 for j in range(49)]
S = [j//7+j%7 for j in range(49)]
PROFILE = [[max(0,h-s*abs(x-c)) for x in range(13)]
           for c in range(3,10) for h in range(3,7) for s in range(1,4)]
LIMIT = 28


def combine(f,g):
    return [min(9,f[D[j]]+g[S[j]]) for j in range(49)]


def calibrate(table):
    for f in PROFILE:
        for g in PROFILE:
            if all(min(9,f[D[j]]+g[S[j]])==table[j] for j in range(49)):
                return [f,g]
    raise ValueError("uncalibrated lamp")


def schedule(table,alternatives):
    # Cover both one-band alternatives and untested diagonal coordinates.
    remaining = set(range(49))
    routes = []
    groups = list(range(len(alternatives)))
    lines = [set(),set()]
    for step in range(LIMIT):
        best = None
        for j in sorted(remaining):
            score = (sum(alternatives[k][j]!=table[j] for k in groups),
                     (D[j] not in lines[0])+(S[j] not in lines[1]),
                     min(9-table[j],3),-abs(j//7-3)-abs(j%7-3),-j)
            if best is None or score>best:
                best,point = score,j
        routes.append(point)
        remaining.remove(point)
        lines[0].add(D[point])
        lines[1].add(S[point])
        groups = [k for k in groups if alternatives[k][point]==table[point]]
    return routes


def settings(t,goals):
    return [min(range(7),key=lambda y:abs(t[7*x+y]-goals[x])) for x in range(7)]


def explain(evidence):
    # Remove the unaffected band. A saturated observation gives a lower bound.
    options = []
    for axis in (0,1):
        coordinates = [D,S][axis]
        other = [S,D][axis]
        background = bands[1-axis]
        low,high = [0]*13,[9]*13
        for j,z in evidence.items():
            line = coordinates[j]
            need = z-background[other[j]]
            low[line] = max(low[line],need)
            if z<9:
                high[line] = min(high[line],need)
        if all(x<=y for x,y in zip(low,high)):
            options.append((axis,low,high))
    return options


def closest(options):
    # Fit a symmetric peak wherever possible and relax only contradicted lines.
    best = None
    for axis,lo,hi in options:
        for shape in PROFILE:
            v = [max(a,min(b,z)) for a,b,z in zip(lo,hi,shape)]
            score = (sum(x!=y for x,y in zip(shape,v)),
                     sum(abs(x-y) for x,y in zip(shape,v)),
                     sum(abs(x-y) for x,y in zip(v,bands[axis])))
            if best is None or score<best:
                best = score
                table = combine(v,bands[1]) if axis==0 else combine(bands[0],v)
    return table


def next_test(options,consistent):
    # Prefer a split between triangular explanations. Otherwise acquire the
    # most uncertain lines with the least clipping by the background.
    best = None
    for j in range(49):
        if j in evidence:
            continue
        histogram = [0]*10
        for t in consistent:
            histogram[t[j]] += 1
        diversity = len(consistent)**2-sum(k*k for k in histogram)
        intervals = []
        for axis,lo,hi in options:
            ix,bg = (D[j],bands[1][S[j]]) if axis==0 else (S[j],bands[0][D[j]])
            intervals.append((min(9,lo[ix]+bg),min(9,hi[ix]+bg)))
        span = sum(b-a for a,b in intervals)
        contrast = 0
        if len(intervals)==2:
            (a,b),(c,d) = intervals
            contrast = (a==b and c==d and a!=c) or (a==b and not c<=a<=d) or (c==d and not a<=c<=b)
        score = (diversity,int(contrast),span,-j)
        if best is None or score>best:
            best,point = score,j
    return point


def diagnose():
    options = explain(evidence)
    consistent = [t for t in alternatives if all(t[j]==z for j,z in evidence.items())]
    if consistent:
        table = min(consistent,key=lambda t:sum(abs(x-y) for x,y in zip(t,base)))
        method = "triangle"
    elif EXTEND and options:
        table = closest(options)
        method = "profile"
    else:
        table = min([base]+alternatives,key=lambda t:sum(abs(t[j]-z) for j,z in evidence.items()))
        method = "residual"
    return table,method,len(consistent),sum(1<<a for a,lo,hi in options),next_test(options,consistent)


def decide(rgb):
    global base,bands,alternatives,route,cursor,anchor,repeats,live,evidence,tick,purpose
    visible = [(j,(rgb[27*(j//7)+3*(j%7)]-40)//20) for j in range(49)
               if rgb[27*(j//7)+3*(j%7)+1]==190]
    goals = [(rgb[x*27+21]-40)//20 for x in range(7)]
    if len(visible)==49:
        base = [z for j,z in visible]
        bands = calibrate(base)
        alternatives = [combine(p,bands[1]) for p in PROFILE if p!=bands[0]]
        alternatives += [combine(bands[0],p) for p in PROFILE if p!=bands[1]]
        route = schedule(base,alternatives)
        cursor,tick = 0,0
        anchor,repeats,live,evidence = None,0,False,{}
    else:
        tick += 1
        (j,z), = visible
        if live:
            if purpose=="recheck" and z==base[j]:
                anchor,repeats,live,evidence = None,0,False,{}
            else:
                evidence[j] = z
        elif z==base[j]:
            anchor,repeats = None,0
        else:
            repeats = repeats+1 if anchor==(j,z) else 1
            anchor = (j,z)
            if repeats>=CONFIRM:
                live,evidence = True,{j:z}
    table,method,count,mask = base,"original",-1,0
    if live:
        table,method,count,mask,point = diagnose()
        if len(evidence)==3 and purpose!="recheck":
            point,purpose = anchor[0],"recheck"
        else:
            purpose = "test"
        status = 2
    elif anchor is not None:
        point,purpose,status = anchor[0],"confirm",1
    else:
        point,purpose,status = route[cursor%len(route)],"watch",0
        cursor += 1
    if tick==LIMIT:
        point,purpose = -1,"end"
    why = {"watch":"核查旧标定","confirm":"复测同一异常位置","test":"区分仍相容的解释",
           "recheck":"核对首个异常是否持续","end":"提交末次预测"}[purpose]
    return [point,table,settings(table,goals),status,purpose,method,count,mask],why

# Append to T41 A unchanged. The observer's proposal never takes the adopted table as input.
propose = decide
RULE = "V"


def decide(rgb):
    global incumbent, previous, sample, stamp, advantage
    action,reason = propose(rgb)
    j,proposal,y,status,request,explanation,nb,mask = action
    old = base
    goals = [(rgb[x*27+21]-40)//20 for x in range(7)]
    if not tick or status!=2:
        incumbent,previous,sample,stamp,advantage = old,None,set(),0,0
        event = "old"
    else:
        # propose() has ingested this value. previous and sample have not.
        pos = next(k for k in range(49) if rgb[27*(k//7)+3*(k%7)+1]==190)
        z = (rgb[27*(pos//7)+3*(pos%7)]-40)//20
        fresh = pos not in sample
        if RULE=="I":
            incumbent,stamp,event = proposal,tick,"now"
        elif RULE=="V":
            ok = (previous is not None and fresh and previous[pos]==z and old[pos]!=z)
            if ok:
                incumbent,stamp,event = previous,tick-1,"validated"
            elif incumbent[pos]!=z:
                event = "revoke" if stamp else "wait"
                incumbent,stamp = old,0
            else:
                event = "keep" if stamp else "wait"
        elif RULE=="L":
            incumbent = old[:]
            for k,v in evidence.items():
                incumbent[k] = v
            stamp,event = tick,"patch"
        elif RULE=="D":
            if previous is not None:
                advantage = advantage*0.75 + (previous[pos]==z) - (old[pos]==z)
            if advantage>0:
                incumbent,stamp,event = proposal,tick,"prefer-new"
            else:
                incumbent,stamp,event = old,0,"prefer-old"
        else:
            raise ValueError("rule")
        previous = proposal
        sample.add(pos)
    text = {"now":"采用当前提案","validated":"异位验证通过，采用上一步提案",
            "revoke":"已采用的表与实测矛盾，撤回","keep":"保留已验证版本",
            "wait":"待异位验证，使用旧表","patch":"只改本轮已测位置",
            "prefer-new":"近期预测支持提案","prefer-old":"近期证据不足，使用旧表",
            "old":"使用原标定"}[event]
    return [j,incumbent,settings(incumbent,goals),status,request,explanation,nb,mask,
            proposal,event,stamp,advantage],text+"。"+reason

# Append to T42 V. Count fresh, unchanged evidence, even before the first opportunity.
validate = decide


def decide(rgb):
    global spent, checked, was_check, last_proposal, stable
    if not tick_started(rgb):
        spent = checked = was_check = False
        last_proposal,stable = None,0
    before = set(sample) if last_proposal is not None else set()
    act,why = validate(rgb)
    j,p = act[0],act[8]
    if act[3]!=2:
        checked = False
        last_proposal,stable = None,0
    else:
        if was_check:
            checked = True
        if last_proposal!=p:
            stable = 0
        elif sample-before:
            stable += 1
        last_proposal = p
    was_check = act[4]=="recheck"
    if (checked and stable>=2 and not spent and act[4]=="test" and p!=act[1] and p[j]==base[j]):
        choices = [k for k in range(49) if k not in sample and p[k]!=base[k]]
        if choices:
            act[0] = max(choices,key=lambda k:abs(p[k]-base[k]))
            spent = True
            why = "提案稳定后改测，原定格 "+str(j)+"。"+why
    return act,why


def tick_started(rgb):
    return sum(rgb[27*(j//7)+3*(j%7)+1]==190 for j in range(49))!=49
