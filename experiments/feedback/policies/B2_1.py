from math import sin, cos, atan2, pi, sqrt

def accel(a,b,v,w,u):
    c=cos(b)
    s=sin(b)
    m=3.5+c
    n=1.25+.5*c
    g=4.9*sin(a+b)
    f=g+14.7*sin(a)-s*w*(v+.5*w)
    z=(u+n*f/m-.5*v*v*s-g)/(1.25-n*n/m)
    return -(n*z+f)/m,z

def step(x,u):
    a,b,v,w=x
    i,j=accel(a,b,v,w,u)
    p,q=v+.1*i,w+.1*j
    k,l=accel(a+.1*v,b+.1*w,p,q,u)
    r,s=v+.1*k,w+.1*l
    h,g=accel(a+.1*p,b+.1*q,r,s,u)
    t,y=v+.2*h,w+.2*g
    e,f=accel(a+.2*r,b+.2*s,t,y,u)
    return (a+(v+2*(p+r)+t)/30,b+(w+2*(q+s)+y)/30,
            v+(i+2*(k+h)+e)/30,w+(j+2*(l+g)+f)/30)

def estimate(rgb):
    c,d,e,f,v,w=[(rgb.index(b'\x50\xe4\xc4',j,j+771)-j)//3-128
                  for j in range(0,4626,771)]
    a,b=atan2(d,c),atan2(f,e)
    v*=pi/32
    w*=9*pi/128
    if pred:
        A,B,V,W=pred
        da=(a-A+pi)%(2*pi)-pi
        db=(b-B+pi)%(2*pi)-pi
        v=max(v-.049,min(v+.049,V+3.6*da))
        w=max(w-.110,min(w+.110,W+3.6*db))
    return a,b,v,w

N=16
pred=None
plan=[]
seed=176
def decide(rgb):
    global pred,plan,seed
    x=estimate(rgb)
    if not plan:
        plan=[1 if x[3]>=0 else -1]*N
    base=plan
    states=[x]
    highs=[-2]
    best=-1e9
    for j in range(N+5):
        if j==0:
            start=0
            seq=base[:]
        elif j<=N:
            start=j-1
            end=min(N,start+1+(seed>>8)%5)
            seq=base[:start]+[-u for u in base[start:end]]+base[end:]
        else:
            start=0
            seq=[]
            u=1 if j%2 else -1
            while len(seq)<N:
                seed=(1664525*seed+1013904223)%4294967296
                seq.extend([u]*(2+(seed>>16)%6))
                u=-u
            seq=seq[:N]
        z=states[start]
        top=highs[start]
        for k in range(start,N):
            if j==N+1:
                a,b,v,w=z
                seq[k]=1 if w+.1*accel(a,b,v,w,0)[1]>=0 else -1
            z=step(z,seq[k])
            a,b,v,w=z
            C=cos(a)
            H=-C-cos(a+b)
            top=max(top,H)
            if not j:
                states.append(z)
                highs.append(top)
            if H>1 and j:
                break
        if not j:
            for k,h in enumerate(highs[1:]):
                if h>1:
                    H=h
                    break
        c=cos(b)
        m=3.5+c
        n=1.25+.5*c
        E=.5*m*v*v+n*v*w+.625*w*w+4.9*(4+H-2*C)
        swing=.5*(m*v+n*w)**2/m+4.9*(sqrt(10+6*c)+H-2*C)
        score=1000-3*k+H if H>1 else min(E,32)+.55*swing+1.8*(2+top)**2
        if score>best:
            best=score
            plan=seq
    u=plan[0]
    pred=step(x,u)
    plan=plan[1:]+plan[-1:]
    return u+1,"预测摆高并调整力矩"
