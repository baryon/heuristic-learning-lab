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

def two_days(lines,peak):
    # Days 10 and 11 belong to the same season. One draw has 63 equal
    # outcomes. We retain integer weights for both pairs of draws.
    last={}
    tail={}
    weights=range(1,126,2)
    def utility(w,mask):
        key=(tuple(w),mask)
        t=last.get(key)
        if t is not None:
            return t
        bins=[0]*15
        for v,(a,b) in enumerate(lines):
            m=min(3,max(w[a],w[b]-1))
            f=3 if peak==v else 1
            bins[0]+=(3-m)*3*f
            g=3+7*((mask>>v)&1)
            for i in range(g,g+m):
                bins[i]+=f
                bins[i+1]+=f
                bins[i+2]+=f
        ev=prev=0
        bonus=[]
        for k,x in enumerate(bins):
            ev+=x*(2*prev+x)*k
            prev+=x
            bonus.append(300*(3969-prev*prev))
        # Index by score after day 10. Only 67..80 depend on the target.
        t=[ev]*67+[ev+x for x in bonus[-2::-1]]+[ev+300*3969]*20
        last[key]=t
        return t
    def prepare(w,c,mask):
        fills=[]
        for i in range(4):
            if w[i]<7:
                w[i]+=1
                fills.append(utility(w,mask))
                w[i]-=1
        offers=[]
        for v,(a,b) in enumerate(lines):
            new=mask^((c[v]<2)<<v)
            base=2+7*(c[v]==1)
            for q in range(1,4):
                x=y=None
                if w[a]>=q:
                    w[a]-=q
                    x=utility(w,new)
                    w[a]+=q
                if w[b]>q:
                    w[b]-=q+1
                    y=utility(w,new)
                    w[b]+=q+1
                if x is None:
                    x,y=y,None
                offers.append((x,y,base+q))
        return fills,offers,{}
    def evaluate(w,c,s):
        key=(tuple(w),tuple(min(2,k) for k in c))
        state=tail.get(key)
        if state is None:
            mask=sum((x==1)<<v for v,x in enumerate(c))
            state=tail[key]=prepare(w,c,mask)
        fills,offers,cache=state
        def at(g):
            score=s+g
            u=min(score,81)
            if u<53:
                u=52
            if u not in cache:
                fill=max((t[u] for t in fills),default=-10**9)
                scores=[]
                for x,y,k in offers:
                    if x is None:
                        scores.extend((fill,fill,fill))
                        continue
                    i=u+k
                    a,b,d=x[i],x[i+1],x[i+2]
                    if y is not None:
                        a=max(a,y[i])
                        b=max(b,y[i+1])
                        d=max(d,y[i+2])
                    r=k*3969
                    scores.extend((max(fill,a+r),max(fill,b+r+3969),max(fill,d+r+7938)))
                scores+=scores[peak*9:peak*9+9]*2
                scores.sort()
                cache[u]=sum(x*i for x,i in zip(scores,weights))
            return cache[u]+score*3969**2
        return at
    return evaluate

def values(lines,w,c,s,e,n):
    if n==1:
        return lambda g:s+g+300*(s+g>=81)
    if n==3:
        return e(w,c,s)
    if n==2:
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
    if n==3:
        e=two_days(lines,season[1])
    elif n>2:
        e=forecast(lines,season[1:])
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
        return act,"按末两日订单分布估计过线概率和收益"
    return act,"联合前瞻两日，按下一批订单的条件分布评估后续最优选择"
