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
        gain=3.9 if age<3 or abs(da)+abs(db)>.015 else 1.25
        v=max(v-.049,min(v+.049,V+gain*da))
        w=max(w-.110,min(w+.110,W+gain*db))
        if gain<2:
            a-=.36*da
            b-=.36*db
    return a,b,v,w

N=16
pred=None
plan=[]
age=0
def decide(rgb):
    global pred,plan,age
    x=estimate(rgb)
    age+=1
    if not plan:
        plan=[1 if x[3]>=0 else -1]*N
    path=[x]
    highs=[-2]
    best=-1e9
    stop=N
    for j in range(-5,N):
        start=max(0,j)
        if start>=stop:
            break
        seq=plan[:]
        if j in (-4,-3):
            sign=1 if j==-4 else -1
            for k in range(N):
                seq[k]=sign*(-1 if ((k+age%4)//(4+age%3))%2 else 1)
        elif j==-1:
            opposite=-seq[0]
            seq[0]=0
        elif j==0:
            seq[0]=opposite
        elif j>0:
            span=1 if seq[j]!=seq[j-1] else 1+(age*3+j*2)%5
            for k in range(j,min(N,j+span)):
                seq[k]=-seq[k] or (1 if age%2 else -1)
        states=path[:start+1]
        peaks=highs[:start+1]
        z=states[-1]
        top=peaks[-1]
        for k in range(start,stop):
            if j==-2:
                a,b,v,w=z
                seq[k]=1 if w+.1*accel(a,b,v,w,0)[1]>=0 else -1
            z=step(z,seq[k])
            a,b,v,w=z
            C=cos(a)
            H=-C-cos(a+b)
            top=max(top,H)
            states.append(z)
            peaks.append(top)
            if H>1:
                score=1000-3*k+H
                break
        else:
            if best>900:
                continue
            c=cos(b)
            m=3.5+c
            n=1.25+.5*c
            E=.5*m*v*v+n*v*w+.625*w*w+4.9*(4+H-2*C)
            swing=.5*(m*v+n*w)**2/m+4.9*(sqrt(10+6*c)+H-2*C)
            score=min(E,32)+.55*swing+1.8*(2+top)**2
        if score>best:
            best=score
            plan,path,highs=seq,states,peaks
            stop=k+1
    u=plan[0]
    pred=path[1]
    plan=plan[1:]+[1 if path[-1][3]>0 else -1]
    return u+1,"逐段修正摆起计划"
