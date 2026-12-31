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

tail=[]
turn=0

def choose(z):
    global tail,turn
    turn+=1
    e=energy(z)
    if abs(z[3])>8:
        tail=[]
        return (-1 if z[3]>0 else 1),"抑制空转"
    if e<14:
        tail=[]
        best=-1e9
        for u in (-1,1):
            first=step(z,u)
            for v in (-1,1):
                second=step(first,v)
                for w in (-1,1):
                    state=step(second,w)
                    for i in range(11):
                        state=step(state,pump(state))
                    val=energy(state)
                    if val>best:
                        best=val
                        pick=u
        return pick,"预测摆动增能"

    horizon=22 if e<24 else 17
    best=-1e9
    # Roll out last plan, feedback and delayed constant torques.
    for mode in range(0 if tail else 1,15):
        start=0
        path=[z]
        seq=[]
        if 4<=mode<8:
            start=6*(mode//2-1)
            if len(actions)<=start:
                continue
            seq=actions[:start]
            path=orbit[:start+1]
        if mode>=9:
            depth=len(plan)
            start=0 if mode==9 else (7*mode+3*turn)%depth
            end=start+1+(turn+mode)%4
            path=states[:start+1]
            seq=plan[:start]
            base=plan
        for i in range(start,horizon):
            if 100-i<=best:
                break
            s=path[-1]
            if mode>=9 and i<len(base):
                u=-base[i] if i<end else base[i]
            elif mode==0 and i<len(tail):
                u=tail[i]
            elif 2<=mode<8:
                u=1 if mode%2 else -1
            elif mode==8:
                u=-1 if s[2]>0 else 1
            else:
                u=pump(s)
            seq.append(u)
            state=step(s,u)
            path.append(state)
            a,b,w,v=state
            height=-cos(a)-cos(a+b)
            if height>1:
                val=99-i+min(height-1,.7)
            else:
                val=height+.12*min(34,energy(state))-.015*i-.08*max(0,abs(v)-4)
            if val>best:
                best=val
                plan=seq[:]
                states=path[:]
            if height>1 or abs(v)>8:
                break
        if mode==1:
            orbit,actions=path,seq
    tail=plan[1:]
    return plan[0],"滚动修正摆高路径"
