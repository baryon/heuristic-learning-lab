from functools import lru_cache

previous = None
remaining = 200
probs = (.42,.46,.50)
sides = tuple((1-p)/2 for p in probs)
weights = (1/6, 4/6, 1/6)

def build():
    # One continuation policy for all three possible transition laws.
    w0,w1,w2 = weights
    p0,p1,p2 = probs
    q0,q1,q2 = sides
    a = b = c = [0.]*63 + [1.]
    P = [0.]*63 + [p0*w0 + p1*w1 + p2*w2]
    Q = [0.]*63 + [q0*w0 + q1*w1 + q2*w2]
    table = [(a,b,c)]
    for _ in range(remaining):
        A,B,C = a.copy(),b.copy(),c.copy()
        F,G = P.copy(),Q.copy()
        for i,l,d,r,u in active:
            h = l if P[l] > P[r] else r
            v = d if P[d] > P[u] else u
            if P[h]+(Q[d]+Q[u]) > P[v]+(Q[l]+Q[r]):
                x,y,z = h,d,u
            else:
                x,y,z = v,l,r
            A[i] = p0*a[x] + q0*(a[y]+a[z])
            B[i] = p1*b[x] + q1*(b[y]+b[z])
            C[i] = p2*c[x] + q2*(c[y]+c[z])
            s,t,f = w0*A[i],w1*B[i],w2*C[i]
            F[i] = p0*s+p1*t+p2*f
            G[i] = q0*s+q1*t+q2*f
        a,b,c,P,Q = A,B,C,F,G
        table.append((a,b,c))
    return table

def decide(rgb):
    global previous,remaining,edges,active,table,weights
    pos = rgb[::3].index(80)
    if previous is None:
        edges = {}
        for i in range(63):
            if rgb[3*i] != 237:
                edges[i] = (i-1 if i%8 else i, i+8 if i<56 else i,
                            i+1 if i%8<7 else i, i-8 if i>=8 else i)
        active = [(i,*e) for i,e in edges.items()]
    else:
        x,a = previous
        e = edges[x]
        direct = e[a] == pos
        side = (e[a-1] == pos) + (e[(a+1)%4] == pos)
        w = [z*(direct*p + side*q) for z,p,q in zip(weights,probs,sides)]
        total = sum(w)
        weights = tuple(z/total for z in w)
    if remaining % 20 == 0:
        table = build()

    horizon = min(remaining,5)

    @lru_cache(None)
    def mass(i,j,k):
        return tuple(w*p**i*q**j*(p+q)**k
                     for w,p,q in zip(weights,probs,sides))

    @lru_cache(None)
    def value(x,i,j,k):
        if x == 63:
            return sum(mass(i,j,k))
        if x not in edges:
            return 0.
        if i+j+k == horizon:
            a,b,c = table[remaining-horizon]
            s,t,f = mass(i,j,k)
            return a[x]*s+b[x]*t+c[x]*f
        return max(actions(x,i,j,k))

    def actions(x,i,j,k):
        e = edges[x]
        scores = []
        for a,y in enumerate(e):
            l,r = e[a-1], e[(a+1)%4]
            if y == l or y == r:
                other = r if y == l else l
                s = value(y,i,j,k+1) + value(other,i,j+1,k)
            else:
                s = value(y,i+1,j,k)+value(l,i,j+1,k)+value(r,i,j+1,k)
            scores.append(s)
        return scores

    scores = actions(pos,0,0,0)
    a = scores.index(max(scores))
    value.cache_clear()
    mass.cache_clear()
    previous = pos,a
    remaining -= 1
    return a,'按滑移观测更新概率，结合五步前瞻和后续共用路线决策'
