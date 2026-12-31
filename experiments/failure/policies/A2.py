P=[(10+i)/30 for i in range(18)]
W=[5.]+[1.]*17
T=0
G={}
D=(-1,8,1,-8)

def policy(p,h):
    q=(1-p)*.5
    v=[0.]*63+[1.]
    w=v[:]
    for _ in range(h):
        for i,(l,d,r,u) in G.items():
            a,b,c,e=v[l],v[d],v[r],v[u]
            x=p*(a if a>c else c)+q*(b+e)
            y=p*(b if b>e else e)+q*(a+c)
            w[i]=x if x>y else y
        v,w=w,v
    return v

def decide(rgb):
    global T,W,last,act
    red=rgb[::3]
    pos=red.index(80)
    if not T:
        for i,x in enumerate(red):
            if x!=237 and i!=63:
                G[i]=(i-1 if i%8 else i,i+8 if i<56 else i,
                      i+1 if i%8!=7 else i,i-8 if i>=8 else i)
    else:
        g=G[last]
        hit=int(g[act]==pos)
        slip=(int(g[act-1]==pos)+int(g[(act+1)%4]==pos))*.5
        W=[w*(p*hit+(1-p)*slip) for p,w in zip(P,W)]
        z=sum(W)
        W=[w/z for w in W]
    h=200-T
    k=min(h-1,5,48//(T+5))
    tails=[]
    for j in range(k+1):
        weights=[w*p**j*(1-p)**(k-j) for w,p in zip(W,P)]
        mass=sum(weights)
        mean=sum(w*p for w,p in zip(weights,P))/mass
        v=policy(mean,h-1-k)
        tails.append([x*mass for x in v])
    for depth in range(k,-1,-1):
        layer=[]
        for j in range(depth or 1):
            if depth:
                a,b=tails[j],tails[j+1]
            else:
                a=[x*(1-mean) for x in tails[0]]
                b=[x*mean for x in tails[0]]
            v=[0.]*64
            v[63]=a[63]+b[63]
            for i,(l,d,r,u) in G.items():
                x=(a[d]+a[u])*.5
                y=(a[l]+a[r])*.5
                scores=(b[l]+x,b[d]+y,b[r]+x,b[u]+y)
                v[i]=max(scores)
                if not depth and i==pos:
                    act=scores.index(v[i])
            layer.append(v)
        if depth==1:
            break
        tails=layer
    if k:
        a,b=tails
        l,d,r,u=G[pos]
        x=(a[d]+a[u])*.5
        y=(a[l]+a[r])*.5
        scores=(b[l]+x,b[d]+y,b[r]+x,b[u]+y)
        act=scores.index(max(scores))
    last=pos
    T+=1
    return act,'按剩余步数选择到达概率最高的方向'
