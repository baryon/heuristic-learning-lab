turn = 0
models = []
weights = []

def build(p,h,prior):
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
    weights.append(prior)

from functools import lru_cache

def choose(s,h):
    # Equal counts of each observation type give the same posterior.
    depth = min(h,7)

    @lru_cache(None)
    def mass(t,f,b):
        return tuple(w*p**f*q**(t-f-b)*(p+q)**b
                     for w,(p,q,_) in zip(weights,models))

    @lru_cache(None)
    def plan(i,t,f,b):
        if i==63:
            return sum(mass(t,f,b)),0
        if t==depth:
            return sum(w*m[2][h-t][i]
                       for w,m in zip(mass(t,f,b),models)),0
        best = -1.
        for a,opts in moves[i]:
            v = 0.
            for j,k in opts:
                v += plan(j,t+1,f+(k==2),b+(k==3))[0]
            if v>best:
                best,act = v,a
        return best,act

    act = plan(s,0,0,0)[1]
    plan.cache_clear()
    mass.cache_clear()
    return act

def decide(rgb):
    global turn,safe,holes,moves,last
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
        for i,prior in enumerate((1,6,15,20,15,6,1)):
            build((34+2*i)/100,200,prior)
    if turn:
        k = dict(last)[s]
        for i,(p,q,_) in enumerate(models):
            weights[i] *= p if k==2 else q if k==1 else p+q
        z = sum(weights)
        for i in range(len(weights)):
            weights[i] /= z
    h = 200-turn
    a = choose(s,h)
    last = dict(moves[s])[a]
    turn += 1
    return a,"向"+"左下右上"[a]+"行进"
