P=(1/3,.39,.45,.51,.57,.63,.69,.75,.81,.86,.9)
W=[2/12]+[1/12]*10
T=[]
turn=0
gamma=1-1e-13

def init(rgb):
    global moves,cells
    moves=[(i-(i%8>0),i+8*(i<56),i+(i%8<7),i-8*(i>=8))
           for i in range(64)]
    cells=[(i,*moves[i]) for i in range(63) if rgb[3*i]!=237]
    for p in P:
        q=(1-p)*.5
        v=[0.]*63+[1.]
        table=[v]
        for _ in range(184):
            u=[0.]*63+[1.]
            for i,l,d,r,b in cells:
                x,y,z,w=v[l],v[d],v[r],v[b]
                a=p*(x if x>z else z)+q*(y+w)
                c=p*(y if y>w else w)+q*(x+z)
                u[i]=gamma*(a if a>c else c)
            table.append(u)
            v=u
        T.append(table)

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
    h=min(n,16 if turn<12 else 12 if turn<35 else 9)
    # Approximate planning treats intended and slipped moves as observable.
    # The real posterior below merges moves that share a destination.
    layer=[]
    for j in range(h+1):
        mix=[w*p**j*(1-p)**(h-j) for w,p in zip(W,P)]
        a=[0.]*64
        for k,table in zip(mix,T):
            for i,v in enumerate(table[n-h]):
                a[i]+=k*v
        layer.append(a)
    for depth in range(h-1,0,-1):
        nxt=[]
        for slip,straight in zip(layer,layer[1:]):
            v=[0.]*63+[slip[63]+straight[63]]
            for i,l,d,r,b in cells:
                x=max(straight[l],straight[r])+.5*(slip[d]+slip[b])
                y=max(straight[d],straight[b])+.5*(slip[l]+slip[r])
                v[i]=gamma*max(x,y)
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
