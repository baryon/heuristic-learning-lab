from functools import lru_cache

turn = 0
models = []
seen = [0]*4

def build(p,h):
    q = (1-p)/2
    v = [0.0]*63+[1.0]
    hist = [v]
    for _ in range(h):
        z = v.copy()
        for i,l,d,r,u in safe:
            a,b,c,e = v[l],v[d],v[r],v[u]
            x = (a if a>c else c)*p+(b+e)*q
            y = (b if b>e else e)*p+(a+c)*q
            z[i] = x if x>y else y
        hist.append(z)
        v = z
    models.append((p,q,hist))

@lru_cache(None)
def values(f,g,b):
    # Unnormalized joint win probabilities for all positions.
    if f+g+b==depth:
        # Expand (p+q) only at leaves, where the action is known per model.
        if b:
            return [x+y for x,y in zip(values(f+1,g,b-1),values(f,g+1,b-1))]
        v = [0.0]*64
        for w,p,q,col in belief:
            m = w*p**f*q**g
            for i,t in enumerate(col):
                v[i] += m*t
        return v
    F = values(f+1,g,b)
    G = values(f,g+1,b)
    B = values(f,g,b+1)
    v = [0.0]*63+[F[63]+2*G[63]]
    for i,l,d,r,u in plain:
        x = (F[l] if F[l]>F[r] else F[r])+G[d]+G[u]
        y = (F[d] if F[d]>F[u] else F[u])+G[l]+G[r]
        v[i] = x if x>y else y
    for i,a,c in corners:
        v[i] = max(F[a]+G[c]+G[i],F[c]+G[a]+G[i],B[i]+max(G[a],G[c]))
    return v

def decide(rgb):
    global turn,safe,plain,corners,moves,last,depth,belief
    red = rgb[::3]
    s = red.index(80)
    if not turn:
        holes = {i for i,c in enumerate(red) if c==237}
        safe,plain,corners = [],[],[]
        moves = {}
        for i in range(63):
            if i in holes:
                continue
            n = (i-1 if i%8 else i,i+8 if i<56 else i,
                 i+1 if i%8<7 else i,i-8 if i>=8 else i)
            safe.append((i,*n))
            if n.count(i)==2:
                corners.append((i,*(x for x in n if x!=i)))
            else:
                plain.append((i,*n))
            moves[i] = {}
            for a in (1,2,0,3):
                opts = {}
                for j,k in ((a,2),(a-1,1),((a+1)%4,1)):
                    x = n[j]
                    opts[x] = opts.get(x,0)+k
                moves[i][a] = opts
    else:
        seen[last[s]] += 1
    h = 200-turn
    if turn<4:
        for i in range((0,2,1,3)[turn],33,4):
            build(1/3+17*i/960,h)
    depth = min(h,9 if turn<4 else 15)
    belief = [(p**seen[2]*q**seen[1]*(p+q)**seen[3],p,q,hist[h-depth])
              for p,q,hist in models]
    v = (None,values(0,1,0),values(1,0,0),values(0,0,1))
    a = max(moves[s],key=lambda a: sum(v[k][x] for x,k in moves[s][a].items()))
    values.cache_clear()
    last = moves[s][a]
    turn += 1
    return a,"向"+"左下右上"[a]+"行进"
