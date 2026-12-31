P = [(10+i)/30 for i in range(18)]
W = [5.] + [1.]*17
G = {}
V = {}
T = 0
K = 24


def prepare(i):
    p = P[i]
    q = (1-p)*.5
    v = [0.]*63+[1.]
    rows = [v]
    for _ in range(200-K):
        w = [0.]*63+[1.]
        for s,(l,d,r,u) in G.items():
            a,b,c,e = v[l],v[d],v[r],v[u]
            x = p*(a if a>c else c)+q*(b+e)
            y = p*(b if b>e else e)+q*(a+c)
            w[s] = x if x>y else y
        rows.append(w)
        v = w
    V[i] = rows


def decide(rgb):
    global T,W,last,act
    red = rgb[::3]
    pos = red.index(80)
    if T == 0:
        for s,color in enumerate(red):
            if color != 237 and s != 63:
                G[s] = (s-1 if s%8 else s,s+8 if s<56 else s,
                        s+1 if s%8!=7 else s,s-8 if s>=8 else s)
        for i in (*range(0,17,2),17):
            prepare(i)
    else:
        g = G[last]
        hit = g[act] == pos
        slip = ((g[act-1]==pos)+(g[(act+1)%4]==pos))*.5
        W = [w*(p*hit+(1-p)*slip) for p,w in zip(P,W)]
        z = sum(W)
        W = [w/z for w in W]
        if T == 1:
            for i in range(1,16,2):
                prepare(i)

    h = 200-T
    k = min(h,K)
    # At the search frontier, assume the parameter becomes known.
    # On the first move split uncomputed prior mass between neighbors.
    weights = W[:] 
    if T == 0:
        for i in range(1,16,2):
            weights[i-1] += .5*W[i]
            weights[i+1] += .5*W[i]
    layer = [[0.]*64 for _ in range(k+1)]
    for i,rows in V.items():
        p = P[i]
        v = rows[h-k]
        for j,row in enumerate(layer):
            m = weights[i]*p**j*(1-p)**(k-j)
            for s in range(64):
                row[s] += m*v[s]

    # Each entry includes the likelihood of one ordered outcome history.
    # Merge histories with equal counts of intended moves and slips.
    for depth in range(k-1,0,-1):
        for j in range(depth+1):
            a,b = layer[j],layer[j+1]
            w = [0.]*64
            w[63] = a[63]+b[63]
            for s,(l,d,r,u) in G.items():
                x = (b[l] if b[l]>b[r] else b[r])+.5*(a[d]+a[u])
                y = (b[d] if b[d]>b[u] else b[u])+.5*(a[l]+a[r])
                w[s] = x if x>y else y
            layer[j] = w

    a,b = layer[:2]
    l,d,r,u = G[pos]
    x,y = .5*(a[d]+a[u]),.5*(a[l]+a[r])
    scores = (b[l]+x,b[d]+y,b[r]+x,b[u]+y)
    act = scores.index(max(scores))
    T += 1
    last = pos
    return act,'结合滑移观测和剩余步数，选择预计胜率最高的方向'
