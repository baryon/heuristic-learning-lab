from functools import lru_cache

prev=None
steps=200

def build(p):
    q=(1-p)/2
    v=[0.]*64+[1.]
    v[63]=1.
    t=[v]
    for _ in range(200):
        v=[max(p*max(v[l],v[r])+q*(v[u]+v[d]),
               p*max(v[u],v[d])+q*(v[l]+v[r]))
           for l,d,r,u in edges]
        v.append(1.)
        t.append(v)
    return t

def decide(rgb):
    global prev,steps,edges,models,weights
    pos=next(i for i in range(64) if rgb[3*i]==80)
    if prev is None:
        edges=[]
        for i in range(64):
            if rgb[3*i]==237:
                edges.append((i,)*4)
            elif i==63:
                edges.append((64,)*4)
            else:
                edges.append((i-1 if i%8 else i,min(i+8,i if i>=56 else 63),
                              i+1 if i%8<7 else i,i-8 if i>=8 else i))
        models=[]
        for k in range(9):
            p=1/3+k*(.9-1/3)/8
            models.append((p,(1-p)/2,build(p)))
        weights=[1.5]+[1.]*7+[.5]
    else:
        x,a=prev
        e=edges[x]
        s=(e[a]==pos)
        b=(e[a-1]==pos)+(e[(a+1)%4]==pos)
        weights=[w*(s*p+b*q) for w,(p,q,t) in zip(weights,models)]
        total=sum(weights) or 1
        weights=[w/total for w in weights]
    h=min(steps,4)
    @lru_cache(None)
    def value(x,i,j,k):
        left=h-i-j-k
        if not left or x==63 or edges[x]==(x,)*4:
            return sum(w*p**i*q**j*(p+q)**k*t[steps-h+left][x]
                       for w,(p,q,t) in zip(weights,models))
        return max(actions(x,i,j,k))
    def actions(x,i,j,k):
        e=edges[x]
        out=[]
        for a,y in enumerate(e):
            l,r=e[a-1],e[(a+1)%4]
            if y==l or y==r:
                score=value(y,i,j,k+1)+value(r if y==l else l,i,j+1,k)
            else:
                score=value(y,i+1,j,k)+value(l,i,j+1,k)+value(r,i,j+1,k)
            out.append(score)
        return out
    scores=actions(pos,0,0,0)
    a=scores.index(max(scores))
    value.cache_clear()
    prev=pos,a
    steps-=1
    return a,'按剩余步数选择预计到达率最高的方向'
