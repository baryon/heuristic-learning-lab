"""Inference for five-tool score rankings."""
from itertools import product
from collections import Counter
from math import log

D = '01234'
R = range(5)
K = range(1,7)

# Behavioural normal form through depth twelve. A unique highest cap only
# needs one level more than the second highest cap.
def _canonical(c):
    a,b = sorted(c)[-2:]
    return b<=a+1

_CAPS = tuple(c for c in product(K,repeat=5) if _canonical(c))
_ALL = (1<<len(_CAPS))-1
_GE = tuple(tuple(sum(1<<j for j,c in enumerate(_CAPS) if c[i]>=v)
                  for v in range(8)) for i in R)
_OLD = sum(1<<j for j,c in enumerate(_CAPS) if len(set(c))==1)

def _masks(rows):
    live = _ALL
    for t,y in rows:
        raw = [0]*5
        order = list(R)
        for x,j in zip(map(int,t),map(int,y)):
            if not raw[x]:
                if order.index(x)!=j: return 0
            else:
                # Conditional on x's score, each competitor wins iff its
                # count and cap both reach one explicit threshold.
                ok = 0
                for h in range(1,min(raw[x],6)+1):
                    pool = live&_GE[x][h]
                    if raw[x]>h: pool &= ~_GE[x][h+1]
                    if not pool: continue
                    blocks = [pool]
                    v = h
                    for z in order:
                        if z==x:
                            v += 1
                        elif raw[z]>=v:
                            yes = _GE[z][v]
                            nxt = [0]*(len(blocks)+1)
                            for k,m in enumerate(blocks):
                                nxt[k] |= m & ~yes
                                nxt[k+1] |= m & yes
                            blocks = nxt
                    if j<len(blocks): ok |= blocks[j]
                live = ok
                if not live: return 0
            order.remove(x)
            order.insert(0,x)
            raw[x] += 1
    return live

def _read(m,t,check=''):
    box = list(R)
    scores = [0]*5
    answer = ''
    if len(m)==5:
        for i,a in enumerate(t):
            x = int(a)
            if check:
                if box[int(check[i])]!=x: return False
            else:
                answer += D[box.index(x)]
            scores[x] = min(m[x],scores[x]+1)
            box.remove(x)
            box.insert(0,x)
            box.sort(key=scores.__getitem__,reverse=True)
        return True if check else answer

    kind,p,q = m
    counts = [0]*5
    last = -1
    run = 0
    past = []
    for i,a in enumerate(t):
        x = int(a)
        pos = box.index(x)
        if check:
            if D[pos]!=check[i]: return False
        else:
            answer += D[pos]
        counts[x] += 1
        run = run+1 if last==x else 1
        past.append(x)
        if kind=='streak':
            scores[x] = max(scores[x],min(counts[x],p),run)
        elif kind=='window':
            scores[x] += 1
            if len(past)>p: scores[past[-p-1]] -= 1
        elif kind=='weights':
            scores[x] += p[x]
        elif kind=='bias':
            scores[x] = counts[x]+p[x]
        elif kind=='skip':
            if x!=last: scores[x] += 1
        elif kind=='lag':
            scores = [0]*5
            for d,z in enumerate(reversed(past)): scores[z]+=p[d]
        elif kind=='depth':
            scores[x] += 1 + int(pos>=p)
        elif kind=='extra':
            scores[x] = counts[x]+int(counts[x]>=p)*q
        elif kind=='cycle':
            scores[x] = counts[x]%p
        elif kind=='reverse':
            scores[x] = -min(counts[x],p)
        elif kind=='first':
            scores[x] = min(counts[x],p if x==past[0] else q)
        elif kind=='tie':
            scores[x] = min(counts[x],p)
        last = x
        tie = q if kind in ('tie','window','reverse') else 0
        if tie==0:
            box.remove(x)
            box.insert(0,x)
        elif tie==2: box = list(R)
        elif tie==3: box = list(dict.fromkeys(past+list(R)))
        elif tie==4: box = list(dict.fromkeys(past[::-1]+list(R)))
        elif tie==5:
            box.remove(x)
            box.append(x)
        box.sort(key=scores.__getitem__,reverse=True)
    return True if check else answer

def predict(model,tape):
    return _read(model,tape)

def _specs():
    for p in K:
        if p<6: yield ['streak',p,0]
        for tie in (1,2,3,5):
            yield ['tie',p,tie]
        for tie in (0,1):
            yield ['reverse',p,tie]
        for q in K:
            if p!=q: yield ['first',p,q]
    for p in range(3,11):
        for tie in (0,4,1):
            yield ['window',p,tie]
    yield ['skip',0,0]
    for p in range(1,5):
        yield ['depth',p,0]
    for p in range(2,7):
        yield ['cycle',p,0]
        if p<6: yield ['extra',p,-1]
    for v in (0.55,0.65,0.7,0.75,0.8,0.85,0.9,0.95):
        yield ['lag',[round(10**8*v**k) for k in range(12)],0]
    for weights in product(range(3),repeat=5):
        if min(weights)==0 and max(weights)>0:
            yield ['weights',tuple(x+1 for x in weights),0]
            yield ['bias',weights,0]

def _klass(a,b):
    if a==b==6: return 0
    return 3*min(a,b)-2+(a>b)*2+(a<b)

_TYPES = ((6,6),)+tuple(c for k in range(1,6)
                        for c in ((k,k),(k,k+1),(k+1,k)))

def _two(t):
    # Probe templates use two labels and are scored by whole transcript.
    # Initial placement relative to unrequested tools is cap independent.
    return tuple(_read(c+(6,6,6),t) for c in _TYPES)

def _templates():
    patterns = set()
    for k in range(1,6):
        patterns.add('00'+'10'*k)
        patterns.add('0'*(k+1)+'1'*k+'0')
        patterns.add('01'*(k+1))
        for off in range(k):
            u = '0'*(off+1)+'1'*(off+1)+'01'*(k-off-1)
            for suffix in ('00','01','100','0110','0100','0010','1010'):
                if 4<=len(u+suffix)<=12: patterns.add(u+suffix)
    index = {}
    for t in sorted(patterns,key=lambda t:(len(t),t)):
        vec = _two(t)
        groups = tuple(vec.index(s) for s in vec)
        if len(set(groups))>1: index.setdefault(groups,t)
    return tuple((t,g) for g,t in index.items())

_PROBES = _templates()
_PAIRS = tuple((x,y) for x in R for y in R if x!=y)

def _unpack(bits):
    while bits:
        v = bits&-bits
        yield _CAPS[v.bit_length()-1]
        bits ^= v

def _convert(t,x,y):
    return ''.join(D[x] if a=='0' else D[y] for a in t)

def _primary(live):
    # Prefer shared caps, then medoids under pairwise predictive differences.
    if live&_OLD:
        return list(_unpack(live&_OLD))[-1]
    cs = list(_unpack(live))
    if len(cs)==1: return cs[0]
    def rank(c):
        score = 0
        for x in R:
            for y in range(x):
                a,b = c[x],c[y]
                g = _klass(a,b)
                score += penalties[x,y][g]
        return score,len(set(c)),-sum(c)
    penalties = {}
    for x in R:
        for y in range(x):
            counts = Counter(_klass(c[x],c[y]) for c in cs)
            table = []
            for i,(a,b) in enumerate(_TYPES):
                cost = 0
                for j,mass in counts.items():
                    if i==j: continue
                    h,k = _TYPES[j]
                    cost += mass*4**(5-min(a,b,h,k))
                table.append(cost)
            penalties[x,y]=table
    return min(cs,key=rank)

def _cap_tests(cs,remaining):
    # Multiple probes can be equivalent on the surviving subset. Keep
    # short representatives, with the full directed staircases available.
    for x,y in _PAIRS:
        freq = Counter(_klass(c[x],c[y]) for c in cs)
        if len(freq)<=1: continue
        seen = set()
        for t,g in _PROBES:
            n = len(t)
            if n>remaining: break
            sig = tuple(g[i] for i in freq)
            if len(set(sig))==1: continue
            label = tuple(sig.index(z) for z in sig)
            if label in seen: continue
            seen.add(label)
            sizes = Counter()
            for i,v in freq.items(): sizes[g[i]] += v
            yield _convert(t,x,y),sizes

def _chain(cs,remaining,rows):
    # When high caps are still possible, each potentially 5/6 split costs
    # a full 12 steps on one leading tool. Reserve a probe for each.
    if remaining<12: return ''
    left = set(cs)
    todo = [x for x in R if any(c[x]==6 and c[:x]+(5,)+c[x+1:] in left for c in cs)]
    if not todo or len(todo)*12<remaining: return ''
    floor = [min(c[i] for c in cs) for i in R]
    prob = [sum(c[i]>=5 for c in cs) for i in R]
    tested = []
    for t,y in rows:
        if len(t)==12 and len(set(t))==2:
            x = int(t[-1])
            if t[:-1].count(t[-1])==6:
                tested.append((x,int(next(a for a in t if a!=t[-1]))))
    x = tested[-1][1] if tested and tested[-1][1] in todo else min(todo,key=prob.__getitem__)
    options = [i for i in R if i!=x]
    certified = [i for i in options if floor[i]>=5]
    if certified:
        y = certified[0]
    elif len(todo)>1:
        y = max((i for i in todo if i!=x),key=prob.__getitem__)
    else:
        y = max(options,key=prob.__getitem__)
    if len(tested)==1:
        return D[x]*6+D[y]*5+D[x]
    if len(tested)==2 and floor[x]>=2:
        return D[y]+D[x]*3+(D[y]+D[x])*4
    return D[x]*2+(D[y]+D[x])*5

def _pick(cs,remaining):
    best = None
    tape = ''
    n = len(cs)
    for t,sizes in _cap_tests(cs,remaining):
        h = log(n)-sum(v*log(v) for v in sizes.values())/n
        # Reward complete resolution, then entropy discounted by test cost.
        cost = len(t)
        score = (int(len(sizes)==n), h/(cost**0.48),-max(sizes.values()),-cost)
        if best is None or score>best:
            best,tape = score,t
    return tape

def _other_probes(remaining):
    # Include deliberate interruptions, long runs, and relabelled controls.
    seen = set()
    for x,y in _PAIRS:
        for k in range(1,6):
            for t in ('00'+'10'*k, '0'*(k+1)+'1'*k+'0',
                      '1'+'0'*(k+1)+'1'*(k-1)+'0',
                      '01'*(k+1),'0'*(k+1)+'1'*(k+1)):
                if len(t)>remaining: continue
                s = _convert(t,x,y)
                if s not in seen:
                    seen.add(s)
                    yield s
    for n in range(120):
        z = (n*17912603+5239)%244140625
        tape = ''
        for _ in range(min(remaining,12)):
            tape += D[z%5]
            z //= 5
        if tape: yield tape

def _separate(models,remaining):
    if remaining<2 or len(models)<2: return ''
    best = None
    tape = ''
    pool = models[:20]
    for t in _other_probes(remaining):
        reads = [_read(m,t) for m in pool]
        split = Counter(reads)
        if len(split)<2: continue
        end = max(i+1 for i in range(len(t)) if len({s[:i] for s in reads})<len(split))
        score = (len(split),-max(split.values()),-end)
        if best is None or score>best:
            best,tape = score,t[:end]
    return tape

def infer(rows,remaining):
    live = _masks(rows)
    reject = not bool(live&_OLD)
    if live:
        model = _primary(live)
        if live.bit_count()>1:
            cs = list(_unpack(live))
            t = _chain(cs,remaining,rows)
            if t and all(_read(c,t)==_read(model,t) for c in cs):
                t = ''
            if not t: t = _pick(cs,min(12,remaining))
            return reject,model,False,t
    extras = [m for m in _specs() if all(_read(m,t,y) for t,y in rows)]
    if live: extras.insert(0,model)
    if extras:
        return reject,extras[0],len(extras)==1,_separate(extras,min(12,remaining))
    return reject,(6,6,6,6,6),False,''
