P = [(10+i)/30 for i in range(18)]
W = [5.] + [1.]*17
G = {}
V = {}
T = 0
K = 24
plan = []
hits = 0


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


def build(h,pos):
    global hits
    hits = 0
    # Use a short search at corners until departures are observable.
    k = min(K,h) if pos in (0,7,56) else h
    layer = [[0.]*64 for _ in range(k+1)]
    if k == h:
        for j,row in enumerate(layer):
            row[63] = sum(w*p**j*(1-p)**(k-j) for p,w in zip(P,W))
    else:
        for i,(p,w) in enumerate(zip(P,W)):
            if i in V:
                v = V[i][h-k]
            else:
                v = [(a+b)*.5 for a,b in zip(V[i-1][h-k],V[i+1][h-k])]
            for j,row in enumerate(layer):
                m = w*p**j*(1-p)**(k-j)
                for s in range(64):
                    row[s] += m*v[s]

    # Each value includes the mass of one ordered observation history.
    # Tables are stored in reverse time, indexed by number of hits.
    for depth in range(k-1,-1,-1):
        moves = []
        for j in range(depth+1):
            a,b = layer[j],layer[j+1]
            w = [0.]*64
            w[63] = a[63]+b[63]
            choice = bytearray(64)
            for s,(l,d,r,u) in G.items():
                x = (b[l] if b[l]>b[r] else b[r])+.5*(a[d]+a[u])
                y = (b[d] if b[d]>b[u] else b[u])+.5*(a[l]+a[r])
                if x > y:
                    w[s] = x
                    choice[s] = 0 if b[l]>b[r] else 2
                else:
                    w[s] = y
                    choice[s] = 3 if b[u]>b[d] else 1
            layer[j] = w
            moves.append(choice)
        if k == h or depth == 0:
            plan.append(moves)


def decide(rgb):
    global T,W,last,act,hits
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
        if hit and slip:
            plan.clear()
        hits += hit

    if not plan:
        build(200-T,pos)
    act = plan.pop()[hits][pos]
    T += 1
    last = pos
    return act,'根据滑移记录和剩余步数选择胜率最高的方向'
