from functools import lru_cache

models=[]
left=200

def init(red):
    global near,holes
    near=[]
    holes={i for i,x in enumerate(red) if x==237}
    cells=[]
    for i in range(64):
        r,c=divmod(i,8)
        n=(i-1 if c else i, i+8 if r<7 else i,
           i+1 if c<7 else i, i-8 if r else i)
        near.append(n)
        if i not in holes and i!=63:
            cells.append((i,*n))

    # Terminal estimate for the search assumes p becomes known.
    for k in range(11):
        p=(100+17*k)/300
        q=(1-p)*.5
        v=[1.]*63+[0.]
        table=[v]
        for _ in range(195):
            w=v.copy()
            for i,l,d,r,u in cells:
                a,b,c,e=v[l],v[d],v[r],v[u]
                x=p*(a if a<c else c)+q*(b+e)
                y=p*(b if b<e else e)+q*(a+c)
                w[i]=x if x<y else y
            table.append(w)
            v=w
        models.append([p,q,1.5 if k==0 else 1.,table])

def decide(rgb):
    global left,last,action
    red=rgb[::3]
    pos=red.index(80)
    if not models:
        init(red)
    else:
        n=near[last]
        hit=n[action]==pos
        side=(n[action-1]==pos)+(n[(action+1)%4]==pos)
        for m in models:
            m[2]*=hit*m[0]+side*m[1]

    depth=min(5,left)
    tail=left-depth

    # h, s, b count straight, sideways and ambiguous corner observations.
    @lru_cache(None)
    def weights(h,s,b):
        return tuple(m*p**h*q**s*(p+q)**b for p,q,m,_ in models)

    # Joint failure mass includes the probability of this history.
    @lru_cache(None)
    def value(i,h,s,b):
        if i==63:
            return 0.
        if i in holes:
            return sum(weights(h,s,b))
        if h+s+b==depth:
            return sum(w*m[3][tail][i]
                       for w,m in zip(weights(h,s,b),models))
        n=near[i]
        side=[value(j,h,s+1,b) for j in n]
        costs=[]
        for a,j in enumerate(n):
            l,r=a-1,(a+1)%4
            if j==n[l] or j==n[r]:
                # A wall collision reveals only that one of two moves occurred.
                x=value(j,h,s,b+1)+side[r if j==n[l] else l]
            else:
                x=value(j,h+1,s,b)+side[l]+side[r]
            costs.append(x)
        if h+s+b==0:
            global action
            action=min((1,2,0,3),key=costs.__getitem__)
        return min(costs)

    value(pos,0,0,0)
    value.cache_clear()
    weights.cache_clear()
    last=pos
    left-=1
    mean=sum(m*p for p,q,m,_ in models)/sum(m[2] for m in models)
    return action,'向%s，直行估计%.2f'%('左下右上'[action],mean)
