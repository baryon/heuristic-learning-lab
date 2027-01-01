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

def last_pair(lines,peak,last):
    # Each byte of a packed histogram is a count among 63 equiprobable orders.
    # Infeasible orders have zero gain, so their mass can be inferred.
    hist=[0]
    for q in (1,2,3):
        hist.append(hist[-1]+(0x010101<<(8*(2+q))))
    coeff=[1+2*(v==last) for v in range(5)]
    bits=(1,8,64,512)
    by_water={}
    rows={}
    tables={}
    def row(z,mask):
        key=z*32+mask
        if key in rows:
            return rows[key]
        if z not in by_water:
            w=(z&7,(z>>3)&7,(z>>6)&7,z>>9)
            by_water[z]=[hist[min(3,max(w[a],w[b]-1))]*f for (a,b),f in zip(lines,coeff)]
        a,b,c,d,e=by_water[z]
        h=((a<<56 if mask&1 else a)+(b<<56 if mask&2 else b)
          +(c<<56 if mask&4 else c)+(d<<56 if mask&8 else d)
          +(e<<56 if mask&16 else e))
        if h not in tables:
            cnt=0
            wins=[]
            for k in range(14,0,-1):
                cnt+=(h>>(8*k))&255
                wins.append(3969-(63-cnt)**2)
            ev=sum(wins)
            # Entry s is 3969 times the utility for score s before the last day.
            tables[h]=[s*3969+ev+300*f for s,f in enumerate([0]*67+wins+[3969]*48)]
        rows[key]=tables[h]
        return rows[key]
    actions={}
    cache={}
    weights=range(1,126,2)
    def estimate(w,c,s):
        z=w[0]+8*w[1]+64*w[2]+512*w[3]
        key=(z,tuple(c),s)
        if key in cache:
            return cache[key]
        state=key[:2]
        if state not in actions:
            mask=sum(1<<v for v,k in enumerate(c) if k==1)
            fills=[row(z+t,mask) for i,t in enumerate(bits) if w[i]<7]
            options=[]
            for v,(a,b) in enumerate(lines):
                after=mask^(1<<v) if c[v]<2 else mask
                bonus=7 if c[v]==1 else 0
                for q in range(1,4):
                    left=row(z-bits[a]*q,after) if w[a]>=q else None
                    right=row(z-bits[b]*(q+1),after) if w[b]>q else None
                    if left or right:
                        options.append((q+2+bonus,left or right,right or left,3 if peak==v else 1))
            actions[state]=fills,options
        fills,options=actions[state]
        refill=max((x[s] for x in fills),default=-1)
        scores=[]
        for gain,x,y,m in options:
            g=s+gain
            scores.extend([max(refill,x[g],y[g]),max(refill,x[g+1],y[g+1]),
                           max(refill,x[g+2],y[g+2])]*m)
        scores.extend([refill]*(63-len(scores)))
        scores.sort()
        cache[key]=sum(x*y for x,y in zip(scores,weights))
        return cache[key]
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
    if n==3:
        e=last_pair(lines,*season[1:])
    elif n>3:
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
    return act,"联合前瞻两日，按下一批订单的条件分布评估后续最优选择"
