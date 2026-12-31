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
def tail(f,g,b):
    return [(w*p**f*q**g*(p+q)**b,v) for w,p,q,v in belief]

@lru_cache(None)
def plan(s,f,g,b):
    if s==63 or f+g+b==depth:
        return sum(w*v[s] for w,v in tail(f,g,b)),0
    # The observation at a corner can merge forward and side slips.
    nxt = (None,(f,g+1,b),(f+1,g,b),(f,g,b+1))
    best = -1
    for a,opts in moves[s]:
        total = 0.
        for x,k in opts:
            total += plan(x,*nxt[k])[0]
        if total>best:
            best,act = total,a
    return best,act

def decide(rgb):
    global turn,safe,moves,last,depth,belief
    red = rgb[::3]
    s = red.index(80)
    if not turn:
        holes = {i for i,c in enumerate(red) if c==237}
        safe = []
        moves = {}
        for i in range(63):
            if i in holes:
                continue
            n = (i-1 if i%8 else i,i+8 if i<56 else i,
                 i+1 if i%8<7 else i,i-8 if i>=8 else i)
            safe.append((i,*n))
            moves[i] = []
            for a in (1,2,0,3):
                opts = {}
                for j,k in ((a,2),(a-1,1),((a+1)%4,1)):
                    x = n[j]
                    if x not in holes:
                        opts[x] = opts.get(x,0)+k
                moves[i].append((a,list(opts.items())))
    else:
        seen[last[s]] += 1
    h = 200-turn
    # Refine the grid in batches, using every observation for new models.
    if turn<4:
        for i in range((0,2,1,3)[turn],33,4):
            build(1/3+17*i/960,h)
    depth = min(h,6 if turn<4 else 9)
    belief = [(p**seen[2]*q**seen[1]*(p+q)**seen[3],p,q,hist[h-depth])
              for p,q,hist in models]
    _,a = plan(s,0,0,0)
    plan.cache_clear()
    tail.cache_clear()
    last = dict(dict(moves[s])[a])
    turn += 1
    return a,"向"+"左下右上"[a]+"行进"
