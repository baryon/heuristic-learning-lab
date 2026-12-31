from math import sin, cos, atan2, pi, remainder

tick = bytes.fromhex("50e4c4")
prior = None
plan = ()


def observe(rgb):
    r = []
    for i in range(0,4626,771):
        r.append(((rgb.index(tick,i,i+771)-i)//3-128)/128)
    a,b = atan2(r[1],r[0]),atan2(r[3],r[2])
    u,v = r[4]*4*pi,r[5]*9*pi
    if prior:
        x,y,p,q = prior
        # Angle residuals refine the coarsely quantized speeds.
        da,db = remainder(a-x,2*pi),remainder(b-y,2*pi)
        a,b = a-.36*da,b-.36*db
        p += 2.2*da
        q += 2.2*db
        u = min(u+.048,max(u-.048,p))
        v = min(v+.108,max(v-.108,q))
    return a,b,u,v


def acc(a,b,u,v,t):
    c,s = cos(b),sin(b)
    m,n = 3.5+c,1.25+.5*c
    g = 4.9*sin(a+b)
    f = g+14.7*sin(a)-v*(u+.5*v)*s
    w = (t+n*f/m-.5*u*u*s-g)/(1.25-n*n/m)
    return -(n*w+f)/m,w


def step(state,t):
    a,b,u,v = state
    i,j = acc(a,b,u,v,t)
    p,q = u+.1*i,v+.1*j
    k,l = acc(a+.1*u,b+.1*v,p,q,t)
    r,s = u+.1*k,v+.1*l
    m,n = acc(a+.1*p,b+.1*q,r,s,t)
    x,y = u+.2*m,v+.2*n
    o,z = acc(a+.2*r,b+.2*s,x,y,t)
    return (a+(u+2*(p+r)+x)/30,b+(v+2*(q+s)+y)/30,
            u+(i+2*(k+m)+o)/30,v+(j+2*(l+n)+z)/30)


def select(pool,old):
    # Keep distinct phases of the swing and the last planned continuation.
    pool.sort(reverse=True)
    if pool[0][0]>100:
        return pool[:1]
    keep = []
    for item in pool:
        if item[1]==old:
            keep.append(item)
            break
    for item in pool:
        a,b,u,v = item[2]
        for _,_,(x,y,p,q),_,_ in keep:
            if (abs(a-x)+.6*abs(b-y)+.35*abs(u-p)+.21*abs(v-q)<.20):
                break
        else:
            keep.append(item)
            if len(keep)==4:
                break
    for item in pool:
        if len(keep)==4:
            break
        if item not in keep:
            keep.append(item)
    return keep


def decide(rgb):
    global prior,plan
    start = observe(rgb)
    beam = [(0,(),start,-2,-1)]
    for end in range(1,20,2):
        choices = []
        size = min(end,2)
        for _,path,state,h0,w0 in beam:
            blocks = [(-1,)*size,(1,)*size]
            i = len(path)
            if path==plan[:i] and len(plan)>=end:
                tail = plan[i:end]
                if tail not in blocks:
                    blocks.append(tail)
            for block in blocks:
                st,h,w = state,h0,w0
                for j,t in enumerate(block):
                    st = step(st,t)
                    a,b,u,v = st
                    f,g = -cos(a),-cos(a+b)
                    h,w = max(h,f+g),max(w,f)
                    if f+g>1:
                        score = 200-3*(i+j)+f+g
                        break
                else:
                    c = cos(b)
                    energy = (1.75+.5*c)*u*u+(1.25+.5*c)*u*v+.625*v*v
                    energy += 14.7*f+4.9*g
                    score = energy+4*w+3*h+6*max(h,0)-max(0,abs(v)-5)**2
                choices.append((score,path+block,st,h,w))
        if end==19:
            beam = [max(choices)]
        else:
            beam = select(choices,plan[:end])
        if beam[0][0]>100:
            break
    _,path,_,peak,_ = beam[0]
    plan = path[1:]
    prior = step(start,path[0])
    return path[0]+1,f"预测最高点 {peak:.2f}"
