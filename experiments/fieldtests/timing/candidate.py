def fire(history,goals,k):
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


    def settings(t,goals):
        return [min(range(7),key=lambda y:abs(t[7*x+y]-goals[x])) for x in range(7)]


    def explain(evidence):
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
        best = None
        for axis,lo,hi in options:
            for shape in PROFILE:
                if best is not None and best[0]==0:
                    break
                v = [max(a,min(b,z)) for a,b,z in zip(lo,hi,shape)]
                score = (sum(x!=y for x,y in zip(shape,v)),
                         sum(abs(x-y) for x,y in zip(shape,v)),
                         sum(abs(x-y) for x,y in zip(v,bands[axis])))
                if best is None or score<best:
                    best = score
                    table = combine(v,bands[1]) if axis==0 else combine(bands[0],v)
        return table


    def next_test(options,consistent,evidence):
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


    def diagnose(evidence):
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
        return table,method,len(consistent),sum(1<<a for a,lo,hi in options),next_test(options,consistent,evidence)


    base = list(history[0][2][1])
    bands = calibrate(base)
    start = len(history)-1
    while history[start-1][2][3]==2:
        start -= 1
    obs = {q:z for q,z,a in history[start:]}
    anchor,z = history[start][:2]
    worlds = set()
    for i,ix in enumerate((D,S)):
        if z<base[anchor]:
            delta = [[-d if j==ix[anchor] else 0 for j in range(13)]
                     for d in range(1,bands[i][ix[anchor]]+1)]
        else:
            delta = [[max(0,h-s*abs(j-c)) for j in range(13)]
                     for c in range(2,11) for h in range(2,6) for s in (1,2)]
        for changes in delta:
            row = [max(0,x+y) for x,y in zip(bands[i],changes)]
            world = combine(row,bands[1]) if i==0 else combine(bands[0],row)
            if all(world[q]==v for q,v in obs.items()):
                worlds.add(tuple(world))
    if not worlds or len(worlds)>24:
        return False
    alternatives = [combine(p,bands[1]) for p in PROFILE if p!=bands[0]]
    alternatives += [combine(bands[0],p) for p in PROFILE if p!=bands[1]]
    cache = {}
    scores = {}
    def score(w,table,t):
        key = w,tuple(table)
        if key not in scores:
            y = settings(table,goals)
            scores[key] = sum(abs(w[7*r+y[r]]-g)==min(abs(x-g) for x in w[7*r:7*r+7])
                              for r,g in enumerate(goals))
        n = scores[key]
        return (100*n//7 if t>=13 else 0)+(250 if t==LIMIT and n>=6 else 0)

    def branch(t,obs,inc,p,group,q,spent):
        by_reading = {}
        for w in group:
            by_reading.setdefault(w[q],[]).append(w)
        total = 0
        for v,subset in by_reading.items():
            new = p if p[q]==v!=base[q] else base if inc[q]!=v else inc
            total += sum(score(w,new,t+1) for w in subset)
            if t+1==LIMIT:
                continue
            data = obs.copy()
            data[q] = v
            code = frozenset(data.items())
            if code not in cache:
                cache[code] = diagnose(data)
            prop,_,_,_,j = cache[code]
            wait = branch(t+1,data,new,prop,subset,j,spent)
            if not spent and prop!=new and prop[j]==base[j]:
                choices = [x for x in range(49) if x not in data and prop[x]!=base[x]]
                if choices:
                    x = max(choices,key=lambda a:abs(prop[a]-base[a]))
                    wait = max(wait,branch(t+1,data,new,prop,subset,x,True))
            total += wait
        return total

    a = history[-1][2]
    args = (len(history)-1,obs,a[1],a[8],worlds)
    return branch(*args,k,True)>branch(*args,a[0],False)
