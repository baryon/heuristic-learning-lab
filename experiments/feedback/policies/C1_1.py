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


def value(z,path):
    best=-100
    for i in range(13):
        t=path[i] if i<len(path) else pump(z)
        z=step(z,t)
        e,s,h=metrics(z)
        if h>1:
            return 100-2*i+min(1.8,10*(h-1))
        score=min(33,e)-.6*max(0,e-38)+.56*s+3*h
        best=max(best,score+.19*i)
    return best+.17*min(33,e)


paths=[(x,y,w) for x in (-1,1) for y in (-1,1) for w in (-1,1)]
paths+=[(x,)*4+(y,)*4 for x in (-1,1) for y in (-1,1)]
prev=None


def decide(rgb):
    global prev
    c,s,d,r,u,v=observe(rgb)
    if prev:
        u+=.65*max(-.049,min(.049,prev[2]-u))
        v+=.65*max(-.11,min(.11,prev[3]-v))
    z=atan2(s,c),atan2(r,d),u,v
    e=metrics(z)[0]
    t=pump(z)
    if e>14:
        t=max(paths+[(t,)],key=lambda p:value(z,p))[0]
    prev=step(z,t)
    return t+1,f"能量 {e:.1f}，力矩 {t}"
