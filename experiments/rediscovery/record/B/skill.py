"""Count-limited cabinet induction. All search state is local to infer."""
from itertools import product, permutations
from math import log2

U = tuple(range(5))
PAIRS = tuple(permutations(U, 2))
SPACE = tuple(product(range(1, 7), repeat=5))
ALL = (1 << len(SPACE)) - 1
STRIDE = tuple(6**(4-i) for i in U)


def _levels(step):
    # Bit i corresponds to tuple i in SPACE.
    block = ALL // ((1 << (6*step))-1)
    return (ALL,) + tuple(((1 << ((7-k)*step))-1) * block << ((k-1)*step)
                          for k in range(1,8))


GE = tuple(map(_levels, STRIDE))
EQ = tuple(tuple(a ^ b for a,b in zip(row,row[1:])) for row in GE)
UNIFORM = sum(1 << (1555*i) for i in range(6))
# A unique maximum beyond the second maximum + 1 is unobservable.
CANON = sum(1 << i for i,v in enumerate(SPACE)
            if max(v) <= sorted(v)[-2]+1)


def _caps_read(caps,tape):
    box = '01234'
    count = [0]*5
    out = ''
    for x in tape:
        k = box.index(x)
        out += '01234'[k]
        i = int(x)
        count[i] = min(caps[i], count[i]+1)
        j = sum(s>count[i] for s in count)
        rest = box[:k]+box[k+1:]
        box = rest[:j]+x+rest[j:]
    return out


def _compatible(rows):
    active = CANON
    for tape, slots in rows:
        n = [0]*5
        last = [-i-1 for i in U]
        for i,(x,k) in enumerate(zip(map(int,tape),map(int,slots))):
            # Condition on x's score. Each other tool contributes one
            # comparison bit. Compute the exact rank in parallel for all caps.
            valid = 0
            for z in range(int(n[x]>0),min(6,n[x])+1):
                domain = active & (GE[x][z] if z==n[x] else EQ[x][z])
                if not domain:
                    continue
                counts = [domain,0,0,0,0]
                for a in U:
                    if x==a:
                        continue
                    need = z+int(last[a]<last[x])
                    if n[a]>=need:
                        bit = GE[a][need]
                        for r in range(k,0,-1):
                            counts[r] ^= (counts[r]^counts[r-1]) & bit
                        counts[0] &= ~bit
                valid |= counts[k]
            active = valid
            if not active:
                return 0
            last[x] = i
            n[x] += 1
    return active


def _members(bits):
    while bits:
        lowbit = bits & -bits
        yield SPACE[lowbit.bit_length()-1]
        bits ^= lowbit


def _best(bits):
    # Prefer a common setting, then a small number of exceptions.
    def score(c):
        copies = max(c.count(v) for v in c)
        return copies, -len(set(c)), sum(c)
    return max(_members(bits), key=score)


def _direct(x,y,k):
    # At step 2k+2 in xx(yx)^k, x is behind iff its cap <= min(k,cap_y).
    return EQ[x][k] & GE[y][k]


def _probes(bits,limit):
    # After a positive threshold k, step 2k+5 also tells whether y has
    # strictly higher cap than x. Split only when predictions actually differ.
    for x,y in PAIRS:
        tape = str(x)*2 + (str(y)+str(x))*5
        tail = bits
        cells = []
        for n in range(4,limit+1):
            if n%2==0:
                k = n//2-1
                new = tail & _direct(x,y,k)
                if new:
                    tail ^= new
                    cells.append(new)
                    if tail:
                        yield x,y,tape[:n],cells+[tail]
            elif n>=7:
                k = (n-5)//2
                eq = bits & EQ[x][k] & EQ[y][k]
                gt = bits & EQ[x][k] & GE[y][k+1]
                if eq and gt:
                    cells.remove(eq|gt)
                    cells.extend((eq,gt))
                    yield x,y,tape[:n],cells+([tail] if tail else [])


def _cost(bits):
    # For each coordinate, find the hardest adjacent change still possible
    # with the other four caps fixed.
    total = 0
    for x in U:
        same = bits & (bits >> STRIDE[x])
        for k in (5,4,3,2,1):
            if same & EQ[x][k]:
                total += 2*k+2
                break
    return total


def _design(bits,remaining):
    size = bits.bit_count()
    if size<2 or remaining<4:
        return ''
    base = _cost(bits)
    cache = {}
    best = None
    choice = ''
    for x,y,tape,cells in _probes(bits,min(12,remaining)):
        length = len(tape)
        left = remaining-length
        residual = overflow = ambiguity = entropy = 0.
        worst = 0
        for cell in cells:
            n = cell.bit_count()
            if cell not in cache:
                cache[cell] = 0 if n==1 else _cost(cell)
            work = cache[cell]
            worst = max(worst,n)
            p = n/size
            residual += p*work
            overflow += p*max(0, work-left)
            ambiguity += p*(n>1)
            entropy += p*log2(n)
        if worst==1:
            merit = (2,-length)
        else:
            gain = log2(size)-entropy
            use = (base-residual)/(length+3)
            if base<=remaining:
                utility = gain/(length+3) + .23*use - .16*overflow
            else:
                utility = gain/(length+3) + .055*use
            if length==12:
                # A cap of five cannot be tested against a low reference.
                # Choose references with evidence of a large counter.
                enough = (bits & GE[y][5]).bit_count()/size
                utility += .23*enough
            merit = (1,utility,-ambiguity,-worst,-length)
        if best is None or merit>best:
            best, choice = merit,tape
    return choice


def _rank(model,tape,want=''):
    kind,w,cap,tie = model
    score = [0]*5
    order = list(U)
    last = [-1]*5
    first = [-1]*5
    count = [0]*5
    out = ''
    t = tuple(map(int,tape))
    for i,x in enumerate(t):
        k = order.index(x)
        if want and '01234'[k]!=want[i]:
            return ''
        out += '01234'[k]
        if i==len(t)-1:
            break
        if first[x]<0:
            first[x] = i
        count[x] += 1
        gap = i-last[x] if last[x]>=0 else 20
        last[x] = i
        if kind=='window':
            score[x] += 1
            if i>=w:
                score[t[i-w]] -= 1
        elif kind=='age':
            a,b = w
            score = [a*s for s in score]
            score[x] += b**i
        elif kind=='reset':
            if not i%w:
                score = [0]*5
            score[x] += 1
        elif kind=='forget':
            if not i%w:
                score = [s//2 for s in score]
            score[x] += 1
        elif kind=='gap':
            if gap>w:
                score[x] = 0
            score[x] += 1
        elif kind=='cost':
            score = [w*count[j]+last[j] for j in U]
        elif kind=='offset':
            score = [w[j]+count[j] for j in U]
        elif kind=='step':
            score[x] += (w>>(min(count[x],7)-1))&1
        elif kind=='repeat':
            score[x] += 1 if gap!=1 else w
        elif kind=='slot':
            score[x] += w[k]
        elif kind=='tool':
            score[x] += w[x]
        elif kind=='start':
            score[x] = min(count[x],w[t[0]])
        elif kind=='lag':
            score = [0]*5
            for l,z in enumerate(reversed(t[:i+1])):
                score[z] += w[min(l,len(w)-1)]
        else:
            score[x] += 1
        if cap:
            value = [min(p,cap) for p in score]
        else:
            value = score
        if tie==0:
            order.sort(key=lambda j:16*value[j]+last[j],reverse=True)
        elif tie==1:
            order.sort(key=value.__getitem__,reverse=True)
        elif tie==2:
            order.sort(key=lambda j:16*value[j]-j,reverse=True)
        elif tie==3:
            order.sort(key=lambda j:16*value[j]-last[j],reverse=True)
        elif tie==4:
            order.sort(key=lambda j:16*value[j]-first[j],reverse=True)
        elif tie==5:
            order.sort(key=lambda j:16*value[j]+(j if count[j] else -j),reverse=True)
        else:
            order.sort(key=lambda j:16*value[j]+first[j],reverse=True)
    return out


def _usual():
    # Rival explanations with an effect on long, repeated orders.
    for span in range(2,11):
        for kind in ('window','reset','forget','gap'):
            # A two-step window or reset has the same order as cap one.
            if span>2 or kind not in ('window','reset'):
                yield kind,span,0,0
    for tie in range(1,7):
        for c in (0,1,2,3,4,5):
            yield 'sum',0,c,tie
    for w in (0,2,3):
        yield 'repeat',w,0,0
    for w in range(1,11):
        if w>1:  # Geometric factor 1/2 is exactly recency order.
            yield 'age',(w,w+1),0,0
        yield 'cost',w,0,0


def _extended():
    for tie in range(4):
        for span in range(2,11):
            for kind in ('window','reset','forget','gap'):
                for cap in (0,2,3):
                    yield kind,span,cap,tie
        for w in range(1,128,2):
            yield 'step',w,0,tie
        for kind in ('slot','tool','offset'):
            for weight in (0,2,3):
                for mask in range(1,31):
                    v = tuple(weight if mask>>j&1 else 1 for j in U)
                    yield kind,v,0,tie
        for a,b,c in ((3,2,1),(3,2,0),(3,1,0),(2,1,0)):
            for j in range(1,10):
                for i in range(j+1):
                    yield 'lag',(a,)*i+(b,)*(j-i)+(c,)*(11-j),0,tie
    for a in range(1,6):
        for b in range(a+1,7):
            for mask in range(1,31):
                yield 'start',tuple(a if mask>>j&1 else b for j in U),0,0


def _survive(rows,models,limit):
    out = []
    for m in models:
        if all(_rank(m,t,y) for t,y in rows):
            out.append(m)
            if len(out)>=limit:
                break
    return out


def _vary(tape,bits,primary,alts):
    # Use a different schedule if it preserves every distinction in the
    # proposed experiment. This can expose dependence on temporal order.
    if len(tape)!=12:
        return tape
    a,b = tape[0],tape[2]
    x,y = int(a),int(b)
    small = []
    for u,v in product(range(1,7),repeat=2):
        if bits & EQ[x][u] & EQ[y][v]:
            c = [1]*5
            c[x],c[y] = u,v
            small.append((c,_caps_read(c,tape)))
    def addresses(t):
        seen = {}
        for c,label in small:
            z = _caps_read(c,t)
            if seen.setdefault(z,label)!=label:
                return -1
        expect = _caps_read(primary,t)
        return 100*sum(_rank(m,t)!=expect for m in alts)+len(seen)
    options = [tape,b+a*6+b*4+a,a*6+b*5+a,b*3+a*5+b+a+b+a,
               a*3+b*3+(a+b)*2+a+b,a*2+b*2+a*4+b*3+a]
    return max(options,key=addresses)


def _check(primary, rivals,remaining):
    if not rivals or remaining<2:
        return ''
    tests = set()
    for i,j in PAIRS:
        x,y = str(i),str(j)
        for t in (x*6+y*5+x,x*2+(y+x)*5,x*3+y+x*2+y*3+x+y+x,
                  y+x*6+y*4+x,x*2+'32104'+y+x*3+y,
                  x*3+'01234021'+x,x+'01234'*2+x):
            tests.add(t[:min(12,remaining)])
    gen = 101
    for i in range(48):
        t = ''
        for _ in range(min(12,remaining)):
            gen = (gen*16807)%2147483647
            t += str(gen%5)
        tests.add(t)
    answer = ''
    top = (0,0)
    for t in sorted(tests):
        z = predict(primary,t)
        diffs = [0]*len(t)
        for m in rivals[:16]:
            for i,(a,b) in enumerate(zip(z,predict(m,t))):
                if a!=b:
                    diffs[i] += 1
                    break
        count = 0
        for i,d in enumerate(diffs):
            count += d
            if (count,-i)>top:
                top = count,-i
                answer = t[:i+1]
    return answer

# Last resort: a sparse set of permutations on the observed prefix tree.
# A 4-digit entry is enough for depth <= 7. Longer ones use 6 digits.
_ALPHA = ''.join(chr(i) for i in range(40,121) if i!=92)
_ORDERS = tuple(''.join(p) for p in permutations('01234'))


def _fallback(rows):
    nodes = {}
    for t,y in rows:
        for i in range(1,len(t)):
            nodes.setdefault(t[:i],{})[int(y[i])] = t[i]
    state = {'':'01234'}
    code = ''
    for h,edges in nodes.items():
        x = h[-1]
        base = x+state[h[:-1]].replace(x,'')
        box = list(base)
        for k,v in edges.items():
            z = box.index(v)
            box[z],box[k] = box[k],box[z]
        order = ''.join(box)
        state[h] = order
        if order!=base:
            n = int('1'+h,5)*120+_ORDERS.index(order)
            wide = len(h)>7
            digits = ''
            for i in range(5 if wide else 3):
                n,r = divmod(n,80)
                digits = _ALPHA[r]+digits
            code += _ALPHA[n+40*wide]+digits
    return 'patch',code


def _patched(code,tape):
    d = {}
    i = 0
    while i<len(code):
        n = _ALPHA.index(code[i])
        width = 6 if n>=40 else 4
        n %= 40
        for c in code[i+1:i+width]:
            n = 80*n+_ALPHA.index(c)
        d[n//120] = _ORDERS[n%120]
        i += width
    box = '01234'
    prefix = 1
    out = ''
    for x in tape:
        out += str(box.index(x))
        prefix = 5*prefix+int(x)
        box = d.get(prefix,x+box.replace(x,''))
    return out


def predict(model,tape):
    if model[0]=='patch':
        return _patched(model[1],tape)
    if isinstance(model[0],str):
        return _rank(model,tape)
    return _caps_read(model,tape)


def infer(rows,remaining):
    bits = _compatible(rows)
    reject = not bool(bits&UNIFORM)
    others = _survive(rows,_usual(),16)
    if bits:
        primary = _best(bits)
        tape = _design(bits,remaining)
        if tape:
            return reject,primary,False,_vary(tape,bits,primary,others)
        if bits.bit_count()==1:
            tape = _check(primary,others,remaining)
            return reject,primary,not others,tape
        return reject,primary,False,''
    if not others:
        others = _survive(rows,_extended(),24)
    if others:
        return True,others[0],False,_check(others[0],others[1:],remaining)
    return True,_fallback(rows),False,''
