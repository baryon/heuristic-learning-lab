P=(1/3,.39,.45,.51,.57,.63,.69,.75,.81,.86,.9)
W=[2/12]+[1/12]*10
T=[]
turn=0
gamma=1-1e-13

def init(rgb):
    global moves,cells,corners
    moves=[(i-(i%8>0),i+8*(i<56),i+(i%8<7),i-8*(i>=8))
           for i in range(64)]
    cells=[(i,*moves[i]) for i in range(63) if rgb[3*i]!=237]
    corners=[(i,*(x for x in moves[i] if x!=i))
             for i,*_ in cells if moves[i].count(i)==2]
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
    near=[]
    for k in range(h):
        near.append([t for t in cells if t[0] not in (0,7,56)
                     and abs(s//8-t[0]//8)+abs(s%8-t[0]%8)<=k])
    # layer[c][j] includes c ambiguous corner stays and j known straight moves.
    row=[]
    for j in range(h+1):
        mix=[w*p**j*(1-p)**(h-j) for w,p in zip(W,P)]
        a=[0.]*64
        for k,table in zip(mix,T):
            for i,v in enumerate(table[n-h]):
                a[i]+=k*v
        row.append(a)
    layer=[row]
    for c in range(h):
        row=[[y+.5*x for x,y in zip(a,b)] for a,b in zip(row,row[1:])]
        layer.append(row)
    for depth in range(h-1,0,-1):
        nxt=[]
        for c in range(depth+1):
            prev=layer[c]
            row=[]
            for a,b,z in zip(prev,prev[1:],layer[c+1]):
                v=[0.]*63+[a[63]+b[63]]
                for i,l,d,r,t in near[depth-c]:
                    x=max(b[l],b[r])+.5*(a[d]+a[t])
                    y=max(b[d],b[t])+.5*(a[l]+a[r])
                    v[i]=gamma*max(x,y)
                for i,l,r in corners:
                    v[i]=gamma*max(b[l]+.5*(a[i]+a[r]),
                                   b[r]+.5*(a[i]+a[l]),
                                   z[i]+.5*max(a[l],a[r]))
                row.append(v)
            nxt.append(row)
        layer=nxt
    slip,straight=layer[0]
    m=moves[s]
    scores=[]
    for a in range(4):
        i,j,k=m[a],m[a-1],m[(a+1)%4]
        if i==s and s in (j,k):
            scores.append(layer[1][0][s]+.5*slip[k if j==s else j])
        else:
            scores.append(straight[i]+.5*(slip[j]+slip[k]))
    act=max(range(4),key=scores.__getitem__)
    likelihood=[]
    for p in P:
        f={m[act]:p}
        for i in m[act-1],m[(act+1)%4]:
            f[i]=f.get(i,0)+(1-p)*.5
        likelihood.append(f)
    turn+=1
    return act,'预计到达率 %.2f%%'%(100*scores[act])
