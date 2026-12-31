turn = 0
models = []
weights = []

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
    weights.append(1.0)

def plan(s,w,h,depth):
    if s==63:
        return sum(w),0
    if s in holes:
        return 0.0,0
    if depth==0:
        return sum(t*m[2][h][s] for t,m in zip(w,models)),0
    f = [t*m[0] for t,m in zip(w,models)]
    g = [t*m[1] for t,m in zip(w,models)]
    both = [a+b for a,b in zip(f,g)]
    best = -1
    for a,opts in moves[s]:
        total = 0.
        for nxt,k in opts:
            prob = f if k==2 else g if k==1 else both
            total += plan(nxt,prob,h-1,depth-1)[0]
        if total>best:
            best,act = total,a
    return best,act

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
        for i in range(0,17,2):
            build(1/3+17*i/480,200)
    if turn==1:
        for i in range(1,16,2):
            build(1/3+17*i/480,199)
    if turn:
        k = dict(last)[s]
        for i,(p,q,_) in enumerate(models):
            weights[i] *= p if k==2 else q if k==1 else p+q
        z = sum(weights)
        for i in range(len(weights)):
            weights[i] /= z
    h = 200-turn
    value,a = plan(s,weights,h,min(h,3))
    last = dict(moves[s])[a]
    turn += 1
    return a,"向"+"左下右上"[a]+"行进"
