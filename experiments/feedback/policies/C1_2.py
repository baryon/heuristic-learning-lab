import math
from math import sin,cos,atan2

TICK = bytes.fromhex("50e4c4")
SCALES = (1, 1, 1, 1, 4 * math.pi, 9 * math.pi)


def observe(rgb):
    values = []
    for row, scale in enumerate(SCALES):
        start = row * 771
        i = rgb.index(TICK, start, start + 771) - start
        values.append((i // 3 - 128) * scale / 128)
    return values


def acc(a,b,u,v,t):
    c,s=cos(b),sin(b)
    m,n=3.5+c,1.25+.5*c
    w=4.9*sin(a+b)
    p=s*v*(u+.5*v)-14.7*sin(a)-w
    q=t-.5*s*u*u-w
    y=(m*q-n*p)/(1.25*m-n*n)
    return (p-n*y)/m,y


def step(z,t):
    a,b,u,v=z
    x,y=acc(a,b,u,v,t)
    i,j=u+.1*x,v+.1*y
    l,m=acc(a+.1*u,b+.1*v,i,j,t)
    k,h=u+.1*l,v+.1*m
    r,s=acc(a+.1*i,b+.1*j,k,h,t)
    d,e=u+.2*r,v+.2*s
    f,g=acc(a+.2*k,b+.2*h,d,e,t)
    return (a+(u+2*(i+k)+d)/30,b+(v+2*(j+h)+e)/30,
            max(-SCALES[4],min(SCALES[4],u+(x+2*(l+r)+f)/30)),
            max(-SCALES[5],min(SCALES[5],v+(y+2*(m+s)+g)/30)))


def metrics(z):
    a,b,u,v=z
    c=cos(b)
    m,n=3.5+c,1.25+.5*c
    p=m*u+n*v
    x,y=cos(a),cos(a+b)
    e=19.6-14.7*x-4.9*y+.5*m*u*u+n*u*v+.625*v*v
    slow=19.6-9.8*(3*x+y)/(2.5+1.5*c)**.5+p*p/9
    return e,slow,-x-y


def pump(z):
    return 1 if z[3]+.1*acc(*z,0)[1]>=0 else -1


def roll(z,path,n,limit):
    best=-10000
    moves=[]
    for i in range(min(n,limit)):
        t=path[i] if i<len(path) else pump(z)
        moves.append(t)
        z=step(z,t)
        if limit>n:
            e,s,h=metrics(z)
        else:
            h=-cos(z[0])-cos(z[0]+z[1])
        if h>1:
            return 200-2*i+min(1.8,9*(h-1)),moves
        if limit>n:
            score=min(33,e)-.6*max(0,e-38)+.56*s+4*h+.15*i
            if score>best:
                best=score
                end=i+1
    if limit<=n:
        return -200,moves
    return best+.14*min(33,e),moves[:end]


paths=[(x,)*k+(-x,)*j for x in (-1,1)
       for k,j in ((1,0),(2,2),(4,0),(4,4),(8,0))]
prev=None
plan=[]


def search(z,e):
    n=21 if e<31 else 16
    limit=n+1
    top=-20000
    for p in [plan,()]+paths:
        score,m=roll(z,p,n,limit)
        if score>top:
            top,best=score,m
            if top>130:
                limit=len(m)
    for j in [0,1,3,6]:
        if j>=len(best):
            continue
        p=best.copy()
        p[j]=-p[j]
        score,m=roll(z,p,n,limit)
        if score>top:
            top,best=score,m
            if top>130:
                limit=len(m)
    if limit<=n:
        score,m=roll(z,[0]+best[1:],n,limit)
        if score>top:
            best=m
    return best


def correct(x,v,a,u,scale):
    r=sin(x-a)
    est=u+2.2*r
    return x-.26*r,v+max(-scale,min(scale,est-v))


def decide(rgb):
    global prev,plan
    c,s,d,r,u,v=observe(rgb)
    a,b=atan2(s,c),atan2(r,d)
    if prev:
        a,u=correct(a,u,prev[0],prev[2],.049)
        b,v=correct(b,v,prev[1],prev[3],.11)
    z=a,b,u,v
    e=metrics(z)[0]
    if e>13:
        plan=search(z,e)
        t,plan=plan[0],plan[1:]
    else:
        t=pump(z)
        plan=[]
    prev=step(z,t)
    return t+1,f"能量 {e:.1f}，力矩 {t}"
