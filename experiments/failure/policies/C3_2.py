# Three-point approximation to the uncertainty in the straight rate.
P=(.425,.46,.495)
W=[1/6,2/3,1/6]
T=[]
turn=0
depth=12

def init(rgb):
    global moves,cells
    moves=[(i-(i%8>0),i+8*(i<56),i+(i%8<7),i-8*(i>=8))
           for i in range(64)]
    cells=[(i,*moves[i]) for i in range(63) if rgb[3*i]!=237]
    # Tail policy uses the same action under all hypotheses. Keep separate
    # values to retain the correlation of transition rates across turns.
    for p in P:
        T.append([[0.]*63+[1.]])
    for _ in range(200-depth):
        direct=[0.]*64
        side=[0.]*64
        for p,w,t in zip(P,W,T):
            a=p*w
            b=(1-p)*w*.5
            for i,v in enumerate(t[-1]):
                direct[i]+=a*v
                side[i]+=b*v
        policy=[]
        for i,l,d,r,b in cells:
            x=l if direct[l]>direct[r] else r
            y=d if direct[d]>direct[b] else b
            if direct[x]+side[d]+side[b]>direct[y]+side[l]+side[r]:
                policy.append((i,x,d,b))
            else:
                policy.append((i,y,l,r))
        for p,t in zip(P,T):
            q=(1-p)*.5
            v=t[-1]
            u=[0.]*63+[1.]
            for i,a,b,c in policy:
                u[i]=p*v[a]+q*(v[b]+v[c])
            t.append(u)

def decide(rgb):
    global turn,likelihood,W
    s=next(i for i in range(64) if rgb[3*i]==80)
    if not turn:
        init(rgb)
    else:
        W=[w*f.get(s,0) for w,f in zip(W,likelihood)]
        norm=sum(W)
        W=[w/norm for w in W]
    n=200-turn
    h=min(n,depth)
    layer=[]
    for j in range(h+1):
        mix=[w*p**j*(1-p)**(h-j) for w,p in zip(W,P)]
        a=[0.]*64
        for k,table in zip(mix,T):
            for i,v in enumerate(table[n-h]):
                a[i]+=k*v
        layer.append(a)
    while len(layer)>2:
        nxt=[]
        for slip,straight in zip(layer,layer[1:]):
            v=[0.]*63+[slip[63]+straight[63]]
            for i,l,d,r,b in cells:
                x=max(straight[l],straight[r])+.5*(slip[d]+slip[b])
                y=max(straight[d],straight[b])+.5*(slip[l]+slip[r])
                v[i]=x if x>y else y
            nxt.append(v)
        layer=nxt
    slip,straight=layer
    m=moves[s]
    scores=[straight[m[a]]+.5*(slip[m[a-1]]+slip[m[(a+1)%4]])
            for a in range(4)]
    act=max(range(4),key=scores.__getitem__)
    likelihood=[]
    for p in P:
        f={m[act]:p}
        for i in m[act-1],m[(act+1)%4]:
            f[i]=f.get(i,0)+(1-p)*.5
        likelihood.append(f)
    turn+=1
    return act,'预计到达率 %.2f%%'%(100*scores[act])
