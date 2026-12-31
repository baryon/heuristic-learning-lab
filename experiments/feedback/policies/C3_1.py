from math import sin,cos,atan2,pi

def accel(a,b,w,v,u):
    s,c=sin(b),cos(b)
    d=3.5+c
    h=1.25+.5*c
    g=4.9*sin(a+b)
    f=14.7*sin(a)+g-.5*s*v*(v+2*w)
    y=(u+h*f/d-.5*s*w*w-g)/(1.25-h*h/d)
    return -(h*y+f)/d,y

def step(z,u):
    a,b,w,v=z
    p,q=accel(a,b,w,v,u)
    m,n=w+.1*p,v+.1*q
    r,s=accel(a+.1*w,b+.1*v,m,n,u)
    i,j=w+.1*r,v+.1*s
    t,x=accel(a+.1*m,b+.1*n,i,j,u)
    k,l=w+.2*t,v+.2*x
    y,h=accel(a+.2*i,b+.2*j,k,l,u)
    return (a+(w+2*m+2*i+k)/30,b+(v+2*n+2*j+l)/30,
            w+(p+2*r+2*t+y)/30,v+(q+2*s+2*x+h)/30)

def energy(z):
    a,b,w,v=z
    c=cos(b)
    return (19.6-14.7*cos(a)-4.9*cos(a+b)
            +(.5*(3.5+c)*w+(1.25+.5*c)*v)*w+.625*v*v)

def pump(z):
    v=z[3]+.1*accel(*z,0)[1]
    return 1 if v>=0 else -1

pred=None

def correct(a,w,b,v,limit):
    delta=(a-b+pi)%(2*pi)-pi
    if abs(delta)>.08 or abs(w-v)>.3:
        return a,w
    estimate=.88*v+.12*w+2.4*delta
    return a-.22*delta,min(w+limit,max(w-limit,estimate))

def decide(rgb):
    global pred
    c,s,d,t,w,v=[(rgb.index(b'\x50\xe4\xc4',i,i+771)-i)//3-128
                 for i in range(0,4626,771)]
    z=atan2(s,c),atan2(t,d),w*pi/32,v*9*pi/128
    if pred:
        a,w=correct(z[0],z[2],pred[0],pred[2],pi/64)
        b,v=correct(z[1],z[3],pred[1],pred[3],9*pi/256)
        z=a,b,w,v
    move,reason=choose(z)
    pred=step(z,move)
    return move+1,reason

def choose(z):
    e=energy(z)
    if e<23:
        # Compare energy gain over the next oscillation.
        best=-1e9
        for mask in range(8):
            state=z
            for i in range(14):
                u=(2*((mask>>i)&1)-1) if i<3 else pump(state)
                state=step(state,u)
            val=energy(state)
            if val>best:
                best=val
                pick=mask&1
        return 2*pick-1,"预测摆动增能"
    if abs(z[3])>8:
        return (-1 if z[3]>0 else 1),"抑制空转"
    best=-1e9
    for move in (-1,1):
        root=step(z,move)
        for mode in range(6):
            state=root
            for i in range(1,15):
                a,b,w,v=state
                height=-cos(a)-cos(a+b)
                if height>1:
                    val=100-i+min(height-1,.5)
                else:
                    gain=energy(state)
                    val=height+.115*min(34,gain)-.015*i-.08*max(0,abs(v)-4)
                if val>best:
                    best=val
                    pick=move
                if height>1 or abs(v)>9 or i==14:
                    break
                if mode<2:
                    u=2*mode-1
                elif mode<4:
                    u=2*(mode-2)-1 if i<4 else pump(state)
                elif mode==4:
                    u=pump(state)
                else:
                    u=1 if w<0 else -1
                state=step(state,u)
    return pick,"预测摆高"
