from functools import lru_cache

prev = None
steps = 200

def build(p):
    q = (1-p)/2
    v = [0.]*goal + [1., 0.]
    table = [v]
    for _ in range(200):
        v = [max(p*(v[l] if v[l]>v[r] else v[r])+q*(v[u]+v[d]),
                 p*(v[u] if v[u]>v[d] else v[d])+q*(v[l]+v[r]))
             for l,d,r,u in edges] + [1., 0.]
        table.append(v)
    return p,q,table

def decide(rgb):
    global prev,steps,edges,models,weights,index,goal,corner
    if prev is None:
        safe = [i for i in range(63) if rgb[3*i]!=237]
        goal = len(safe)
        index = [goal+1]*64
        for j,x in enumerate(safe+[63]):
            index[x] = j
        edges = [(index[x-1 if x%8 else x], index[x+8 if x<56 else x],
                  index[x+1 if x%8<7 else x], index[x-8 if x>=8 else x])
                 for x in safe]
        corner = [x in (0,7,56) for x in safe]
        models = [build(1/3+k*(.9-1/3)/8) for k in range(9)]
        weights = [1.5]+[1.]*7+[.5]
    pos = index[next(i for i in range(64) if rgb[3*i]==80)]
    if prev is not None:
        x,a = prev
        e = edges[x]
        s = (e[a]==pos)
        b = (e[a-1]==pos)+(e[(a+1)%4]==pos)
        weights = [w*(s*p+b*q) for w,(p,q,t) in zip(weights,models)]
        total = sum(weights) or 1
        weights = [w/total for w in weights]

    depth = min(steps,9 if prev is None else 11)
    tail = [t[steps-depth] for p,q,t in models]
    @lru_cache(None)
    def mass(i,j,k):
        return tuple(w*p**i*q**j*(p+q)**k for w,(p,q,t)
                     in zip(weights,models))

    @lru_cache(None)
    def value(x,i,j,k):
        if x>goal:
            return 0.
        if x==goal:
            return sum(mass(i,j,k))
        if i+j+k==depth:
            return sum(w*v[x] for w,v in zip(mass(i,j,k),tail))
        if corner[x]:
            return max(actions(x,i,j,k))
        l,d,r,u = edges[x]
        h = max(value(l,i+1,j,k),value(r,i+1,j,k))
        v = max(value(d,i+1,j,k),value(u,i+1,j,k))
        return max(h+value(u,i,j+1,k)+value(d,i,j+1,k),
                   v+value(l,i,j+1,k)+value(r,i,j+1,k))

    def actions(x,i,j,k):
        e = edges[x]
        out = []
        for a,y in enumerate(e):
            l,r = e[a-1],e[(a+1)%4]
            if y==l or y==r:
                score = value(y,i,j,k+1)+value(r if y==l else l,i,j+1,k)
            else:
                score = value(y,i+1,j,k)+value(l,i,j+1,k)+value(r,i,j+1,k)
            out.append(score)
        return out

    scores = actions(pos,0,0,0)
    a = scores.index(max(scores))
    value.cache_clear()
    mass.cache_clear()
    prev = pos,a
    steps -= 1
    return a,'按滑动记录和剩余时间推演各方向的到达概率'
