from functools import lru_cache

models=[]
left=200
h=s=b=0
depth=8

def init(red):
    global near,holes
    near=[]
    holes={i for i,x in enumerate(red) if x==237}
    for i in range(64):
        r,c=divmod(i,8)
        near.append((i-1 if c else i, i+8 if r<7 else i,
                     i+1 if c<7 else i, i-8 if r else i))
    seen={63}
    todo=[63]
    cells=[]
    for i in todo:
        for j in near[i]:
            if j not in seen and j not in holes:
                seen.add(j)
                todo.append(j)
                cells.append((j,*near[j]))

    # Tail failure estimate when the straight probability is known.
    for k in range(11):
        p=(100+17*k)/300
        q=(1-p)*.5
        v=[1.]*63+[0.]
        table=[v]
        for _ in range(200-depth):
            w=v.copy()
            for i,l,d,r,u in cells:
                a,b,c,e=v[l],v[d],v[r],v[u]
                x=p*(a if a<c else c)+q*(b+e)
                y=p*(b if b<e else e)+q*(a+c)
                w[i]=x if x<y else y
            table.append(w)
            v=w
        models.append([p,q,1.5 if k==0 else 1.,table])

# Counts for observed straight, sideways and ambiguous corner moves.
@lru_cache(None)
def weights(h,s,b):
    return tuple(m*p**h*q**s*(p+q)**b for p,q,m,_ in models)

@lru_cache(None)
def value(i,h,s,b):
    if i==63:
        return 0.,0
    if i in holes:
        return sum(weights(h,s,b)),0
    if h+s+b==depth:
        return sum(w*m[3][left-depth][i]
                   for w,m in zip(weights(h,s,b),models)),0
    n=near[i]
    side=[value(j,h,s+1,b)[0] for j in n]
    costs=[]
    for a,j in enumerate(n):
        l,r=a-1,(a+1)%4
        if j==n[l] or j==n[r]:
            x=value(j,h,s,b+1)[0]+side[r if j==n[l] else l]
        else:
            x=value(j,h+1,s,b)[0]+side[l]+side[r]
        costs.append(x)
    choice=min((1,2,0,3),key=costs.__getitem__)
    return costs[choice],choice

def decide(rgb):
    global left,last,action,h,s,b
    red=rgb[::3]
    pos=red.index(80)
    if not models:
        init(red)
    else:
        n=near[last]
        if n[action]!=pos:
            s+=1
        elif pos in (n[action-1],n[(action+1)%4]):
            b+=1
        else:
            h+=1

    # Keep the full policy tree for four decisions, then extend the horizon.
    mass=weights(h,s,b)
    total=sum(mass)
    mean=sum(w*m[0] for w,m in zip(mass,models))/total
    if h+s+b==4 and left>depth:
        for w,m in zip(mass,models):
            m[2]=w/total
        left-=4
        h=s=b=0
        weights.cache_clear()
        value.cache_clear()
    action=value(pos,h,s,b)[1]
    last=pos
    return action,'向%s，直行估计%.2f'%('左下右上'[action],mean)
