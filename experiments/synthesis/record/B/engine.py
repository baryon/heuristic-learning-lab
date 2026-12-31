"""Constraint induction for relative slot machines."""
from itertools import permutations
import legacy

U = tuple(range(5))
PERM = tuple(permutations(U))
INV = tuple(tuple(p.index(i) for i in U) for p in PERM)
ALL = (1 << 120) - 1
EDGE = tuple(tuple(sum(1 << j for j,p in enumerate(PERM) if p[a]==b)
                   for b in U) for a in U)

def _moves(k):
    rest = U[:k]+U[k+1:]
    def move(j):
        return rest[:j]+(k,)+rest[j:]
    def exchange(j):
        p = list(U)
        p[j],p[k] = p[k],p[j]
        return tuple(p)
    return tuple(PERM.index(p) for p in (
        move(0), move(1), U, exchange(0), move(2), move(3), move(4),
        move(max(0,k-1)), exchange(1), exchange(2), U[:k+1][::-1]+U[k+1:],
        U[k:]+U[:k], U[::-1], U[1:]+(0,), (k,)+rest[::-1],
        U[:k]+U[k:][::-1], (4,)+U[:4], exchange(4)))
OPS = tuple(map(_moves,U))
FRONT = tuple(o[0] for o in OPS)
ORDER = tuple(tuple(dict.fromkeys(ops+tuple(range(120)))) for ops in OPS)

def _context(x,k,t,s):
    # s and t exclude the current step. 5 denotes no such item.
    h = s[::-1]
    a = t[::-1]
    n = len(t)
    p,q,r = (h+(5,5,5))[:3]
    u,v,w = (a+(5,5,5))[:3]
    deep = tuple(z for z in s if z>=3)
    d = len(deep)
    run = next((i for i,z in enumerate(h) if z<3),n)
    gap = next((i for i,z in enumerate(h) if z>=3),n)
    i = a.index(x) if x in a else 15
    j = h.index(k) if k in h else 15
    l = deep[-1] if d else 5
    vals = [p,u,n,d,x,q,v,k,run,gap,t.count(x),s.count(k),s.count(4),
            s.count(3),l,len(set(t)),len(set(s)),i,j,r,w,sum(t),sum(s),
            x==u,x==v,k==p,k==q,x==w,k==r,p==q,u==v,x>u,k>p,x==k,
            l==k,5 if i==15 else h[i],5 if j==15 else a[j],
            n-d,(t or (5,))[0],(s or (5,))[0],
            a[gap] if d else 5, i<gap, 5 if i==15 else sum(z>=3 for z in h[:i]),
            d>=2 and deep[-2]==l, d>=2 and deep[-2]==k,
            abs(k-p),abs(x-u), (k+x)%5,(k-x)%5,(p+k)%5,(x+u)%5,
            sum(z>=3 for z in h[:3]),sum(z>=3 for z in h[:2]),
            sum(z>=3 for z in a),sum(z%2 for z in a),sum(z%2 for z in s),
            (0 if not run else h[:run].count(k)),(0 if not run else h[:run].count(4)),
            i<15 and i<run, len(set(a[:i])), len(set(h[:j])),
            sum(z>=2 for z in h),sum(z>=1 for z in h)]
    for z in U:
        vals.extend((s.count(z),t.count(z),h.index(z) if z in h else 15,
                     a.index(z) if z in a else 15))
    return vals

def _value(c,f,m):
    return c[f] % -m if m<0 else (m>>c[f])&1

def _state(g,c):
    if not g:
        return 0
    x = _value(c,g[0],g[1])
    if len(g)==2:
        return x
    y = _value(c,g[2],g[3])
    return (x & y,x | y,x ^ y)[g[4]]

def predict(model,tape):
    if type(model)==int:
        return legacy.read(model,tape)
    g,table,*extra = model
    if extra:
        patch = _unpack(extra[0])
    order = U
    t = tuple(map(int,tape))
    s = ()
    state = 0
    for i,x in enumerate(t):
        k = order.index(x)
        if i+1<len(t):
            if g and g[0]<0:
                j = state
                c = k if g[0]==-1 else x
                state = (g[1]>>(c+5*j))&1
            else:
                j = _state(g,_context(x,k,t[:i],s)) if g else 0
            v = 5*j+k
            a = table[v] if v<len(table) else FRONT[k]
            if extra:
                a = patch.get(int("1"+tape[:i+1],5),a)
            b,c,d,e,f = PERM[a]
            order = order[b],order[c],order[d],order[e],order[f]
        s += (k,)
    return ''.join(map(str,s))

def _data(rows):
    keys,features,paths = [],[],[]
    for tape,slots in rows:
        t,s = tuple(map(int,tape)),tuple(map(int,slots))
        base = len(keys)
        last = {}
        for i,(x,k) in enumerate(zip(t,s)):
            if i:
                prev = last.get(x,0)
                target = s[prev] if x in last else x
                path = tuple(range(base+i-1,base+prev-1,-1))
                paths.append((k,target,path))
            if i<len(s)-1:
                keys.append(k)
                features.append(_context(x,k,t[:i],s[:i]))
            last[x] = i
    return keys,tuple(zip(*features)),paths

def _trim(paths,keys,low):
    # Delete known end segments of a word in unknown permutations.
    one,more = [],[]
    for a,b,path in paths:
        while path and keys[path[0]]<low:
            a = PERM[FRONT[keys[path[0]]]][a]
            path = path[1:]
        while path and keys[path[-1]]<low:
            b = INV[FRONT[keys[path[-1]]]][b]
            path = path[:-1]
        if not path:
            if a!=b:
                return
        elif len(path)==1:
            one.append((path[0],EDGE[a][b]))
        else:
            more.append((a,b,path))
    more.sort(key=lambda p:len(p[2]))
    conflicts = []
    for i,(e,d) in enumerate(one):
        for f,c in one[:i]:
            if keys[e]==keys[f] and not d&c:
                conflicts.append((e,f))
    return one,more,conflicts

def _solve(one,more,idx,dom,budget,limit=42):
    for e,mask in one:
        v = idx[e]
        dom[v] &= mask
        if not dom[v]:
            return
    paths = [(a,b,tuple(map(idx.__getitem__,p))) for a,b,p in more]
    work = [limit]
    def rec(d,paths):
        work[0] -= 1
        if work[0]<0 or budget[0]<0:
            return
        while True:
            budget[0] -= len(paths)+1
            changed = False
            rest = []
            choice = 1000
            for a,b,p in paths:
                left,right = 0,len(p)-1
                while left<right:
                    bits = d[p[left]]
                    x = PERM[(bits & -bits).bit_length()-1][a]
                    if bits & ~EDGE[a][x]:
                        break
                    left += 1
                    a = x
                while left<right:
                    bits = d[p[right]]
                    x = INV[(bits & -bits).bit_length()-1][b]
                    if bits & ~EDGE[x][b]:
                        break
                    right -= 1
                    b = x
                v = p[left]
                if left==right:
                    new = d[v]&EDGE[a][b]
                    if not new:
                        return
                    if new!=d[v]:
                        d[v] = new
                        changed = True
                else:
                    rest.append((a,b,p[left:right+1]))
                    cost = (right-left)*128+d[v].bit_count()
                    if cost<choice:
                        choice = cost
                        branch = v,a
            if not rest:
                yield d
                return
            if not changed:
                break
            paths = rest
        v,a = branch
        bits = d[v]
        for perm in ORDER[v%5]:
            if bits & (1<<perm):
                mask = EDGE[a][PERM[perm][a]]
                sub = d.copy()
                sub[v] = bits&mask
                yield from rec(sub,rest)
                bits &= ~mask
                if not bits or work[0]<=0 or budget[0]<0:
                    return
    yield from rec(dom,paths)

def _atoms(cols,active):
    atoms = {}
    for f,col in enumerate(cols):
        eq = [0]*64
        for i,x in enumerate(col):
            eq[x] |= (1<<i)&active
        base = 1 + (f>=5)*0.4 + (f>=15)*0.6 + (f>=35)*0.7
        def add(m,w):
            a = sum(b for x,b in enumerate(eq) if m>>x&1)
            if a and a!=active:
                key = (a, (f,m))
                atoms[key] = min(atoms.get(key,100),base+w)
        for x,b in enumerate(eq):
            if b:
                add(1<<x,0.3)
                if x:
                    add((1<<x)-1,0.4)
        for j in range(2,6):
            for phase in range(j):
                add(sum(1<<x for x in range(phase,64,j)),0.6*(j-2))
        if f in (0,1,4,5,6,7,14,35,36,38,39,40):
            for m in range(1,32):
                add(m,1.4)
    return sorted((w,g,a) for (a,g),w in atoms.items())

def _gates(keys,cols,low,conflicts):
    active = sum(1<<i for i,k in enumerate(keys) if k>=low)
    atoms = _atoms(cols,active)
    tests = tuple((1<<a)|(1<<b) for a,b in conflicts)
    def ok(mask):
        for pair in tests:
            d = mask & pair
            if not d or d==pair:
                return False
        return True
    yield 0,(),None,1
    for w,g,mask in atoms:
        if ok(mask):
            yield w,g,mask,2
    # Fit every binary automaton with transitions indexed by tool or
    # observed slot. Each bit position represents one event in one row.
    for f in (0,1):
        before = [sum(1<<i for i,x in enumerate(cols[f]) if x==j) for j in U]
        transitions = [sum(b for j,b in enumerate(before) if mask>>j&1)
                       for mask in range(32)]
        for a,off in enumerate(transitions):
            if not a:
                continue
            for b,on in enumerate(transitions):
                if a==b:
                    continue
                z = off
                for j in range(5):
                    prev = z<<1
                    z = (prev&on)|(off&~prev)
                if ok(z) and z&active not in (0,active):
                    length = (a.bit_count()+5-b.bit_count())
                    yield 3.4+.4*min(length,10-length),(-f-1,a+32*b),z&active,2
    # Categorical responses learned directly, including calendar phases.
    for f,c in enumerate(cols):
        for m in (3,4,5,6,7,8):
            if m>3 and (m>max(c)+1 or f>20):
                break
            if any(c[a]%m==c[b]%m for a,b in conflicts):
                continue
            yield 2+m*.55+0.04*f,(f,-m),c,m
    # Form Boolean splits on the training events. Check mandatory separations
    # before trying to infer actions. Orientation of the split is immaterial.
    best = {}
    for w,g,a in atoms:
        if a not in best and (a^active) not in best:
            best[a] = w,g
    subset = list(best.items())[:210]
    combinations = {}
    for i,(a,(w,g)) in enumerate(subset):
        for b,(z,h) in subset[:i]:
            if a & b in (0,a,b) or a|b==active:
                continue
            for m,o in ((a&b,0),(a|b,1),(a^b,2),(a&~b,3),(b&~a,4)):
                if not ok(m):
                    continue
                key = min(m,m^active)
                w2 = 1.2+w+z+0.5*(o==2)
                if key not in combinations or w2<combinations[key][0]:
                    v = g+h+(o,)
                    if o>2:
                        v = (g[0],g[1]^((1<<64)-1) if o==4 else g[1],
                             h[0],h[1]^((1<<64)-1) if o==3 else h[1],0)
                    combinations[key] = w2,v,m
    for w,g,a in sorted(combinations.values())[:4000]:
        yield w,g,a,2

def _price(table,low):
    cost = 0
    seen = set()
    for i,r in enumerate(table):
        k = i%5
        if r==FRONT[k]:
            continue
        if (r,k) in seen:
            cost += .18
            continue
        seen.add((r,k))
        op = OPS[k]
        cost += (1 + .1*op.index(r) if r in op else 4.8)
        if k==4 and table[i-1]!=FRONT[3]:
            if any(a==table[i-1] and b==r for a,b in zip(OPS[3],op)):
                cost -= .85
    return cost

def _complete(dom,low):
    t = [next(r for r in ORDER[i%5] if (1<<r)&d) for i,d in enumerate(dom)]
    yield tuple(t)
    # Try completing underspecified permutations by sharing the operation.
    u = t.copy()
    for i in range(0,len(dom),5):
        for j in range(len(OPS[0])):
            if all(dom[i+k] & (1<<OPS[k][j]) for k in range(low,5)):
                u[i+low:i+5] = [OPS[k][j] for k in range(low,5)]
                break
    if u!=t:
        yield tuple(u)
    for i,d in enumerate(dom):
        if d==ALL or d.bit_count()==1:
            continue
        for r in ORDER[i%5]:
            if r!=t[i] and d&(1<<r):
                yield tuple(t[:i]+[r]+t[i+1:])
                break

def _search(rows):
    keys,cols,paths = _data(rows)
    answers = {}
    for low in (3,2,0):
        data = _trim(paths,keys,low)
        if data is None:
            continue
        one,more,conflicts = data
        budget = [280000]
        cache = {}
        for w,g,mask,n in _gates(keys,cols,low,conflicts):
            if len(answers)>250 or budget[0]<0:
                break
            if n>2:
                idx = [k+5*(c%n) if k>=low else k for k,c in zip(keys,mask)]
            elif n==2:
                idx = [k+5*((mask>>i)&1) if k>=low else k for i,k in enumerate(keys)]
            else:
                idx = keys
            key = bytes(idx)
            if key not in cache:
                fixed = [1<<a for a in FRONT[:low]]
                d = (fixed+[ALL]*(5-low))*n
                cache[key] = [table for dom in _solve(one,more,idx,d,budget,
                                  180 if not g else 48 if n<3 else 22)
                              for table in _complete(dom,low)]
            for table in cache[key]:
                price = w+_price(table,low)
                answers[g,table] = price
        if answers:
            break
    return sorted(answers,key=answers.get)

def _pack(n):
    # Four base-80 digits in JSON-safe characters.
    code = ''
    for j in range(4):
        n,r = divmod(n,80)
        code += chr(40+r+(r>=52))
    return code

def _unpack(s):
    d = {}
    for i in range(0,len(s),4):
        n = 0
        for z in reversed(s[i:i+4]):
            n = n*80+ord(z)-40-(z>'\\')
        d[n//120] = n%120
    return d

def _backoff(rows):
    keys,cols,paths = _data(rows)
    edges = _trim(paths,keys,0)[0]
    score = [[0]*120 for k in U]
    for e,mask in edges:
        for r in range(120):
            score[keys[e]][r] += (mask>>r)&1
    base = tuple(max(ORDER[k],key=score[k].__getitem__) for k in U)
    # Learn exceptions as local permutations on a prefix tree of observed
    # actions. Select the smallest deviation meeting all outgoing observations.
    nodes = {}
    for t,s in rows:
        for i in range(1,len(t)):
            nodes.setdefault(t[:i],{})[int(t[i])] = int(s[i])
    def build(table):
        orders = {'':U}
        code = ''
        for h,ed in nodes.items():
            p = orders[h[:-1]]
            k = p.index(int(h[-1]))
            v = table[k]
            mask = ALL
            for x,a in ed.items():
                mask &= EDGE[a][p.index(x)]
            if not (mask>>v)&1:
                v = max((q for q in ORDER[k] if (mask>>q)&1),
                        key=lambda q: sum(x==y for x,y in zip(PERM[q],PERM[v])))
                code += _pack(int('1'+h,5)*120+v)
            orders[h] = tuple(p[x] for x in PERM[v])
        return (),table,code
    return sorted([build(FRONT),build(base)],key=lambda z:len(z[-1]))

def _probes(primary):
    # Fixed low-discrepancy traversal, plus runs in the predicted slot space.
    sample = list(('01234012','43210432','33443344','43434343',
                   '33333333','44444444','32410234','34201324'))
    n = 7331
    for i in range(152):
        n = (n+149327)%390625
        p = n
        t = ''
        for j in range(8):
            p,r = divmod(p,5)
            t += str(r)
        sample.append(t)
    for seq in ('33333333','44444444','34343434','43434343','23344330',
                '34433440','43344331','33403434','23443243','43443340'):
        t = ''
        for y in seq:
            t += next(x for x in '01234' if predict(primary,t+x)[-1]==y)
        sample.append(t)
    return tuple(dict.fromkeys(sample))

def _ask(live,rows):
    primary = live[0]
    tests = [t for t in _probes(primary) if t not in dict(rows)]
    # Deduplicate functionally identical candidates on a probe sample.
    sigs = set()
    pool = []
    for m in live[:64]:
        sig = tuple(predict(m,t) for t in tests[:14]+tests[-4:])
        if sig not in sigs:
            pool.append(m)
            sigs.add(sig)
            if len(pool)==12:
                break
    top = -1
    chosen = tests[-1]
    rival = primary
    for t in tests:
        ys = [predict(m,t) for m in pool]
        v = sum((1+sum(x!=y for x,y in zip(a,b))*.1)/(1+i+j)
                for i,a in enumerate(ys) for j,b in enumerate(ys[:i]) if a!=b)
        if v>top:
            chosen,top = t,v
            rival = next((m for m,y in zip(pool,ys) if y!=ys[0]),primary)
    if primary==rival:
        for m in live[1:16]:
            for t in tests:
                if predict(primary,t)!=predict(m,t):
                    return primary,m,t
    return primary,rival,chosen

def infer(rows):
    live = legacy.survivors(rows)
    if live:
        return (None,)+_ask(live,rows)
    live = _search(rows)
    if not live:
        live = _backoff(rows)
    return (list(range(len(rows))),)+_ask(live,rows)
