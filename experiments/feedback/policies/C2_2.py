from math import sin,cos,atan2,pi

def acc(x,y,u,v,t):
    z=sin(y)*.5
    c=cos(y)
    a=3.5+c
    b=1.25+.5*c
    f=4.9*sin(x+y)
    r=z*v*(v+2*u)-14.7*sin(x)-f
    w=(a*(t-z*u*u-f)-b*r)/(1.25*a-b*b)
    return (r-b*w)/a,w

def step(x,y,u,v,t):
    a,b=acc(x,y,u,v,t)
    i,j=u+.1*a,v+.1*b
    c,d=acc(x+.1*u,y+.1*v,i,j,t)
    k,l=u+.1*c,v+.1*d
    e,f=acc(x+.1*i,y+.1*j,k,l,t)
    m,n=u+.2*e,v+.2*f
    g,h=acc(x+.2*k,y+.2*l,m,n,t)
    return (x+(u+2*i+2*k+m)/30,y+(v+2*j+2*l+n)/30,
            u+(a+2*c+2*e+g)/30,v+(b+2*d+2*f+h)/30)

def energy(x,y,u,v):
    return (19.6-14.7*cos(x)-4.9*cos(x+y)
            +(1.75+.5*cos(y))*u*u+(1.25+.5*cos(y))*u*v+.625*v*v)

pred=None
plan=[]

def correct(x,u,a,g,h):
    r=(x-a+pi)%(2*pi)-pi
    return x-.36*r,min(u+h,max(u-h,g+1.9*r))

def decide(rgb):
    global pred,plan
    c,s,d,r,u,v=[(rgb.index(b'\x50\xe4\xc4',i)-i)//3-128
                 for i in range(0,4626,771)]
    x,y=atan2(s,c),atan2(r,d)
    u*=pi/32
    v*=9*pi/128
    if pred:
        a,b,g,h=pred
        x,u=correct(x,u,a,g,.0491)
        y,v=correct(y,v,b,h,.1105)
    origin=x,y,u,v
    E=energy(*origin)
    weight=min(21,max(0,E-6))
    N=15 if E<8 else 28 if E<18 else 23
    best=-1e9
    # First compare the old plan with fresh feedback trajectories.
    # Then vary torque intervals and reuse the unchanged prefix.
    edits=[(0,1),(1,2),(4,1),(6,2),(10,2),(13,1)]
    if N>15:
        edits.extend([(17,2),(20,1),(3,4),(8,3),(0,2)])
    for mode in range(5+len(edits)):
        if mode<5:
            base=plan if mode==0 else ()
            start=end=0
            path=[(origin,-3)]
            seq=[]
        else:
            start,width=edits[mode-5]
            if start>=len(winner):
                continue
            end=start+width
            base=winner
            path=states[:start+1]
            seq=base[:start]
        (x,y,u,v),peak=path[-1]
        for j in range(start,N):
            if j<len(base):
                t=-base[j] if j<end else base[j]
            else:
                w=v
                if mode in (2,3):
                    w+=.11*acc(x,y,u,v,0)[1]
                if mode==4:
                    w+=.85*u
                if E>34 and abs(v)>6:
                    w=-v
                t=1 if w>=0 else -1
                if mode==3 and j==0:
                    t=-t
            seq.append(t)
            x,y,u,v=step(x,y,u,v,t)
            height=-cos(x)-cos(x+y)
            if height>peak:
                peak=height
            path.append(((x,y,u,v),peak))
            if height>1:
                score=1000-3*j+height
                break
            if abs(v)>27 or abs(u)>12:
                score=-100
                break
        else:
            e=energy(x,y,u,v)
            score=min(e,32)-.35*max(0,e-32)+weight*peak
        if score>best:
            best=score
            winner=seq
            states=path
        if best>1000:
            break
    plan=winner[1:]
    pred=states[1][0]
    return 1+winner[0],f'滚动预测 {len(winner)} 步 E={E:.1f}'
