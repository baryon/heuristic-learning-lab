def tail(lines, peak):
    # Encode the number of villages able to serve q=1,2,3 in six
    # three-bit fields (unbonused/bonused), with seasonal weights.
    fields=[]
    for v,(a,b) in enumerate(lines):
        f=3 if v==peak else 1
        fields.append([[[f*(0,1,9,73)[min(3,max(x,y-1))]<<shift
                         for y in range(8)] for x in range(8)] for shift in (0,9)])
    # The combined key determines the full day-11 payout distribution.
    payouts={}
    def payoff(key):
        counts=[0]*15
        for g in (3,4,5,10,11,12):
            f=key&7
            key >>= 3
            counts[g]+=f
            counts[g+1]+=f
            counts[g+2]+=f
        total=63-sum(counts)
        loss=[]
        for count in counts[:14]:
            total+=count
            loss.append(total*total)
        ev=14*3969-sum(loss)
        u=[3969*i+ev for i in range(67)]
        u.extend(3969*(67+i)+ev+300*(3969-x) for i,x in enumerate(reversed(loss)))
        u.extend(3969*i+ev+300*3969 for i in range(81,123))
        return u

    # Day 10 has two independent orders. Reuse lists across prices on day 9.
    recipes={}
    (a,b),(d,f),(g,h),(i,j),(k,l)=lines
    def recipe(w,c):
        key=tuple(w),tuple(min(x,2) for x in c)
        if key in recipes:
            return recipes[key]
        masks=[t[x==1] for t,x in zip(fields,c)]
        def get():
            code=(masks[0][w[a]][w[b]]+masks[1][w[d]][w[f]]
                  +masks[2][w[g]][w[h]]+masks[3][w[i]][w[j]]
                  +masks[4][w[k]][w[l]])
            if code not in payouts:
                payouts[code]=payoff(code)
            return payouts[code]
        fills=[]
        for r in range(4):
            if w[r]<7:
                w[r]+=1
                fills.append(get())
                w[r]-=1
        opts=[]
        for v,(x,y) in enumerate(lines):
            old=masks[v]
            masks[v]=fields[v][c[v]==0]
            gain=2+7*(c[v]==1)
            for q in range(1,4):
                main=aux=None
                if w[x]>=q:
                    w[x]-=q
                    main=get()
                    w[x]+=q
                if w[y]>q:
                    w[y]-=q+1
                    aux=get()
                    w[y]+=q+1
                if main is aux:
                    aux=None
                opts.append((gain+q,main or aux,aux if main else None))
            masks[v]=old
        recipes[key]=fills,opts
        return fills,opts

    cache={}
    offset=9*peak
    def value(w,c,s):
        key=tuple(w),tuple(c),s
        if key in cache:
            return cache[key]
        fills,opts=recipe(w,c)
        refill=max((u[s] for u in fills),default=-1)
        values=[]
        for g,u,v in opts:
            x=y=z=refill
            if u:
                t=s+g
                if u[t]>x: x=u[t]
                if u[t+1]>y: y=u[t+1]
                if u[t+2]>z: z=u[t+2]
                if v:
                    if v[t]>x: x=v[t]
                    if v[t+1]>y: y=v[t+1]
                    if v[t+2]>z: z=v[t+2]
            values.extend((x,y,z))
        values.extend(values[offset:offset+9]*2)
        values.sort()
        ans=2*sum(i*x for i,x in enumerate(values))+sum(values)
        cache[key]=ans
        return ans
    return value

def decide(rgb):
    def pixel(y,x):
        i=y*69+x*3
        return rgb[i:i+3]
    def bar(y,x,n):
        i=y*69+x*3
        return n-rgb[i:i+3*n:3].count(53)
    w=[bar(y,3,7) for y in (3,5,7,9)]
    c=[bar(y,21,2) for y in (3,5,7,9,11)]
    src={pixel(y,0):i for i,y in enumerate((3,5,7,9))}
    vill={pixel(y,12):i for i,y in enumerate((3,5,7,9,11))}
    lines=[(src[pixel(y,15)],src[pixel(y,18)]) for y in (3,5,7,9,11)]
    day=rgb[69:105:3].index(244)
    score=10*bar(0,13,10)+bar(1,13,10)
    season=[vill[pixel(0,x)] for x in range(day+2,12)]
    def order(y):
        return vill[pixel(y,3)],bar(y,6,3),bar(y,10,7)
    today=[order(13),order(15)]
    tomorrow=[order(18),order(20)] if day<11 else []
    return plan(w,c,score,lines,today,tomorrow,season)

def choices(w,c,orders,lines):
    for i,(v,q,g) in enumerate(orders):
        for j,r in enumerate(lines[v]):
            if w[r]>=q+j:
                b=w.copy()
                b[r]-=q+j
                h=c.copy()
                h[v]+=1
                yield 2*i+j,b,h,g+7*(h[v]==2)
    for i in range(4):
        if w[i]<7:
            b=w.copy()
            b[i]+=1
            yield i+4,b,c,0

def forecast(lines,season):
    n=len(season)
    prim=[0]*4
    sec=[0]*4
    villages=[]
    for v,(a,b) in enumerate(lines):
        hot=season.count(v)
        calls=(n+2*hot)/7
        prim[a]+=calls
        sec[b]+=calls
        p=0.21
        r=0.50
        miss=(1-p)**(n-hot)*(1-r)**hot
        one=miss*((n-hot)*p/(1-p)+hot*r/(1-r))
        villages.append((a,b,5.95*(1-miss),5.95*(1-miss-one)))
    def soft(x,var):
        return (x+(x*x+var)**.5)*.5
    costs=[]
    for x,y in zip(prim,sec):
        d=2.2*x+.96*y
        costs.append([1.22*soft(d-i+(.58 if x==0 and i else 0),1.34*d) for i in range(8)])
    gross=[.56*soft(2.50*n-i,1.2*n) for i in range(29)]
    def future(w,c,s):
        t=s+6.58*n-gross[sum(w)]
        for i,k in enumerate(w):
            t-=costs[i][k]
        for i,(a,b,p1,p2) in enumerate(villages):
            if c[i]>=2:
                continue
            x,y=w[a],max(0,w[b]-1)
            if c[i]:
                t+=p1*(1-.155*max(0,3-max(x,y)))
            else:
                t+=p2*(1-.138*max(0,5-x-y))
        return t
    return future


def endgame(lines,peak):
    known={}
    def distribution(w,c):
        bins=[0]*15
        for v,(a,b) in enumerate(lines):
            m=min(3,max(w[a],w[b]-1))
            f=1+2*(peak==v)
            bins[0]+=3*(3-m)*f
            gain=2+7*(c[v]==1)
            for q in range(1,m+1):
                bins[gain+q]+=f
                bins[gain+q+1]+=f
                bins[gain+q+2]+=f
        prev=0
        mass=[]
        ev=0
        for k,x in enumerate(bins):
            p=x*(2*prev+x)
            prev+=x
            mass.append(prev**2)
            ev+=p*k
        return ev/3969,mass
    def estimate(w,c,s):
        key=(tuple(w),tuple(c))
        if key not in known:
            known[key]=distribution(w,c)
        ev,mass=known[key]
        return s+ev+300*(1-(mass[min(14,80-s)]/3969 if s<81 else 0))
    return estimate

def values(lines,w,c,s,e,n):
    if n==1:
        return lambda g:s+g+300*(s+g>=81)
    if n in (2,3):
        return lambda g:e(w,c,s+g)
    r=e(w,c,s)
    return lambda g:r+g

def third(lines,peak,w,c,s,e,n):
    refill=-100000
    for i in range(4):
        if w[i]<7:
            w[i]+=1
            refill=max(refill,values(lines,w,c,s,e,n)(0))
            w[i]-=1
    scores=[]
    for v,(a,b) in enumerate(lines):
        c[v]+=1
        gain=2+7*(c[v]==2)
        for q in range(1,4):
            g=gain+q
            x=y=z=refill
            for i,k in ((a,q),(b,q+1)):
                if w[i]>=k:
                    w[i]-=k
                    u=values(lines,w,c,s,e,n)
                    x=max(x,u(g))
                    y=max(y,u(g+1))
                    z=max(z,u(g+2))
                    w[i]+=k
            scores.extend((x,y,z))
        c[v]-=1
    return scores+scores[peak*9:peak*9+9]*2

def plan(w,c,score,lines,today,tomorrow,season):
    if not tomorrow:
        return max(choices(w,c,today,lines),key=lambda p:p[-1])[0],"末日取最高可得分"
    n=len(season)
    if n>3:
        e=forecast(lines,season[1:])
    elif n==3:
        e=tail(lines,season[1])
    elif n==2:
        e=endgame(lines,season[1])
    else:
        e=None
    best=None
    cache={}
    for action,b,h,g in choices(w,c,today,lines):
        alt=None
        for a,z,j,k in choices(b,h,tomorrow,lines):
            s=score+g+k
            if not n:
                if best is None or s>best:
                    act=action
                    best=s
                continue
            key=tuple(z),tuple(j),s
            if key not in cache:
                cache[key]=third(lines,season[0],z,j,s,e,n)
            v=cache[key]
            if alt is None:
                alt=v.copy()
            else:
                for i,x in enumerate(v):
                    if x>alt[i]:
                        alt[i]=x
        if n:
            alt.sort()
            t=sum(x*(2*i+1) for i,x in enumerate(alt))
            if best is None or t>best:
                act=action
                best=t
    if n==3:
        return act,"展开第10天订单和末日得分分布，按达标概率及总分选行动"
    return act,"联合前瞻两日，按下一批订单的条件分布评估后续最优选择"
