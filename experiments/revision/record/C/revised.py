import legacy
from itertools import permutations
from collections import Counter

D = '01234'
R = range(5)
PERM = tuple(permutations(R))

def _apply(s, code):
    a,b,c,d,e = PERM[code]
    return s[a]+s[b]+s[c]+s[d]+s[e]

def _ops(j):
    x = D[j]
    rest = D.replace(x,'')
    insert = [rest[:k]+x+rest[k:] for k in R]
    swap = list(D)
    swap[0],swap[j] = swap[j],swap[0]
    return tuple(PERM.index(tuple(map(int,p))) for p in (
        insert[0],insert[min(1,j)], ''.join(swap), D,
        insert[min(2,j)],insert[max(j-1,0)],insert[4],
        D[:j+1][::-1]+D[j+1:],insert[min(j,3)],
        x+rest[::-1],D[::-1],D[j:]+D[:j],insert[1],insert[2],
        D[1:]+D[0],D[-1]+D[:-1],insert[3]))

OPS = tuple(map(_ops,R))
FRONT = tuple(p[0] for p in OPS)
PREF = tuple(tuple(dict.fromkeys(o + tuple(range(120)))) for o in OPS)
ORDER = tuple(tuple(p.index(x) for x in range(120)) for p in PREF)

# x and j include the current tool and reading. The two histories exclude them.
def _features(t,s,x,j):
    n = len(s)
    p = s[-1] if n else 5
    q = s[-2] if n>1 else 5
    u = t[-1] if n else 5
    v = t[-2] if n>1 else 5
    high = [i for i,z in enumerate(s) if z>=3]
    d = len(high)
    r = 0
    for z in reversed(s):
        if z<3: break
        r += 1
    return (n,p,x,d,q,u,j,r,v,
            s[high[-1]] if d else 5,t[high[-1]] if d else 5,
            n-high[-1] if d else 0,s[0] if n else 5,
            t.count(x),s.count(j),len(set(t)),len(set(s)),sum(s),sum(t),
            n-d,s[-3] if n>=3 else 5,t[-3] if n>=3 else 5,
            int(p==j),int(q==j),int(x==u),int(x==v),
            int(p<j),int(p>j and n>0),int(u<x),int(u>x and n>0),
            int(p==q and n>=2),int(3<=p<5 and j!=p),
            int(3<=q<5)+int(3<=p<5),j+x,j+p,x+u,j+n,x+n,
            int(j==x),int(x==p),int(j==u),
            len(set(t))%2+t.count(x)*2,
            n-1-t[::-1].index(x) if x in t else 9,
            1+t[::-1].index(x) if x in t else 0,
            s[~t[::-1].index(x)] if x in t else 5,
            sum(z>=2 for z in s),len(set(z for z in s if z>=3)),
            *(s.count(i) for i in R),*(t.count(i) for i in R))

# Expression operands reference features, comparisons, and a learned two-state machine.
def _value(e,f,t,s):
    if type(e) is int: return f[e]
    a,b,c = e
    if a == -1:
        state = 0
        for z in (s if b else t):
            state = (c >> (2*z+state)) & 1
        return state
    if a == -2: return _value(b,f,t,s) & _value(c,f,t,s)
    if a == -3: return _value(b,f,t,s) ^ _value(c,f,t,s)
    if a == -5:
        expr,levels = b
        return _value(expr,f,t,s)+levels*_value(c,f,t,s)
    if a == -6:
        return _value(c[_value(b,f,t,s)],f,t,s)
    if a == -4: return 1-_value(b,f,t,s)
    v = f[a]
    if b==0: return int(v==c)
    if b==1: return int(v>=c)
    if b==2: return int((c>>v)&1)
    if b==3: return v%c
    if b==4: return min(v,c)
    return int(v%(b-10)==c)

# Rank by a score attached to each tool. Parameters are in the serialized
# model, including any inferred order over counts or lag coefficients.
def _rankrun(model,tape,check=None):
    _,kind,width,limit,tie,param = model[:6]
    box = D
    history = ''
    answer = ''
    for i,x in enumerate(tape):
        if check:
            if box[int(check[i])]!=x: return False
        else:
            answer += str(box.index(x))
        if i+1==len(tape): break
        if kind!=8 or not history or x!=history[-1]: history += x
        h = history[-width:] if width else history
        vals = [h.count(c) for c in D]
        if limit:
            vals = [min(v,limit) for v in vals]
        if kind==1:
            vals = [param[v] for v in vals]
        elif kind==2:
            vals = [0]*5
            for k,c in enumerate(reversed(h)):
                vals[int(c)] += param[k]
        elif kind==3:
            vals = [v*param[k] for k,v in enumerate(vals)]
        elif kind==4:
            vals = [v+param[k] if v else 0 for k,v in enumerate(vals)]
        elif kind==5:
            vals = [-v for v in vals]
        elif kind==6:
            vals = [param[0]*v+param[1]*history.rfind(c) for c,v in zip(D,vals)]
        elif kind==7:
            vals = [v%param for v in vals]
        if len(model)>6:
            tool,threshold,bonus = model[6]
            if history.count(tool)>=threshold:
                vals[int(tool)] += bonus
        if tie==0: box = x+box.replace(x,'')
        elif tie==2: box = D
        elif tie==3: box = ''.join(dict.fromkeys(history+D))
        elif tie==4: box = box.replace(x,'')+x
        elif tie==6: box = ''.join(dict.fromkeys(history[::-1]+D))
        elif tie==5: box = ''.join(sorted(D,key=lambda c:history.find(c),reverse=True))
        box = ''.join(sorted(box,key=lambda c:vals[int(c)],reverse=True))
    return True if check else answer

def _specs():
    # Small named families, followed by fitted parameters in _orders and _lags.
    for tie in (0,6,1,2,3,4,5):
        for width in (0,2,3,4,5,6):
            for limit in (0,2,3):
                if not width and tie==6: continue
                if width and limit and width<=limit*2: continue
                penalty = (tie!=0)+(width!=0)+(limit!=0)
                yield penalty,['rank',0,width,limit,tie,0]
        if tie==6: continue
        for kind in (5,8):
            yield 2,['rank',kind,0,0,tie,0]
        for p in (2,3,4):
            yield 2,['rank',7,0,0,tie,p]
    for p in range(1,9):
        for q in (1,2):
            yield 3,['rank',6,0,0,0,[p,q]]
    for mult in (0.55,0.65,0.7,0.75,0.8,0.85,0.9,0.95):
        yield 3,['rank',2,0,0,0,[round(1e8*mult**k) for k in range(12)]]
    for kind in (3,4):
        for i in range(3**5):
            weights = [(kind==3)+i//(3**k)%3 for k in R]
            if min(weights)!=(kind==3): continue
            yield 4+.1*sum(weights),['rank',kind,0,0,0,weights]

def _observations(rows):
    # Each prefix tells how many scores strictly exceed the requested
    # tool's score, including ties won by more recent use.
    for tape,y in rows:
        box = D
        counts = [0]*5
        masks = [0]*5
        for x,j in zip(tape,y):
            i = int(x)
            yield (counts[:],masks[:],tuple(map(int,box)),i,int(j))
            counts[i] += 1
            masks = [2*v+(k==i) for k,v in enumerate(masks)]
            box = x+box.replace(x,'')

def _orders(obs):
    # Grow a weak order on frequency classes. At each extension enforce all
    # examples whose largest count is now covered.
    batches = [[] for _ in range(8)]
    for counts,_,box,i,j in obs:
        batches[max(counts)].append((counts,box,i,j))
    levels = max(k for k,b in enumerate(batches) if b)
    live = [[0]]
    for length in range(1,levels+1):
        new = []
        for order in live:
            for v in range(2*max(order)+3):
                rank = v//2
                if v&1:
                    trial = order+[rank]
                else:
                    trial = [a+(a>=rank) for a in order]+[rank]
                for counts,box,i,j in batches[length]:
                    score = trial[counts[i]]
                    n = 0
                    before = True
                    for c in box:
                        if c==i:
                            before = False
                        else:
                            w = trial[counts[c]]
                            n += w>score or (before and w==score)
                    if n!=j: break
                else:
                    new.append(trial)
        live = new[:100]
        if not live: break
    for order in live:
        if order==list(range(len(order))): continue
        # Continue the last trend outside the observed range.
        step = order[-1]-order[-2]
        vals = order+[order[-1]+step*k for k in range(1,13-len(order))]
        yield 4+sum(x>=y for x,y in zip(order,order[1:]))*.2,['rank',1,0,0,0,vals]

def _lags(obs):
    # Learn independent weights of each of the seven preceding lags. Use the
    # smallest repeating period supported by at least two cycles, or hold.
    constraints = []
    for _,masks,box,i,j in obs:
        before = box.index(i)
        constraints.append((masks[i],[(masks[z],k<before)
                    for k,z in enumerate(box) if z!=i],j))
    constraints.sort(key=lambda e:-e[0].bit_count())
    for index in range(1,3**7):
        weights = [index//(3**k)%3 for k in range(7)]
        if 1 not in weights: continue
        table = [0]
        for w in weights:
            table += [v+w for v in table]
        for m,others,j in constraints:
            score = table[m]
            count = 0
            for o,first in others:
                count += table[o]>score or (first and table[o]==score)
            if count!=j: break
        else:
            ext = weights+[weights[-1]]*5
            for k in range(1,4):
                if weights[:-k]==weights[k:]:
                    ext = (weights[:k]*12)[:12]
                    break
            changes = sum(a!=b for a,b in zip(weights,weights[1:]))
            yield 4+changes*.25,['rank',2,0,0,6,ext]

def _rankings(rows):
    obs = list(_observations(rows))
    options = []
    for pool in (_specs(),_orders(obs),_lags(obs)):
        for cost,m in pool:
            if all(_rankrun(m,t,y) for t,y in rows):
                options.append((cost,m))
    options.sort(key=lambda v:v[0])
    return [m for c,m in options[:40]]

def _challenge(primary,rows):
    # If the ranking is otherwise identified, test tool-specific promotion
    # or demotion after a frequency threshold. Require complete replay.
    for n in range(1,6):
        for tool in D:
            for bonus in (1,-1):
                m = primary+[[tool,n,bonus]]
                if all(_rankrun(m,t,y) for t,y in rows):
                    yield m

def predict(model,tape):
    if type(model) is int:
        return legacy.read(model,tape)
    if model[0]=="rank": return _rankrun(model,tape)
    expr, actions = model
    t,s = [],[]
    order = D
    for ch in tape:
        x,j = int(ch),order.index(ch)
        f = _features(t,s,x,j)
        gate = _value(expr,f,t,s)
        order = _apply(order,actions[5*gate+j])
        t.append(x)
        s.append(j)
    return ''.join(map(str,s))

def _data(rows):
    constraints,events = [],[]
    for tape,y in rows:
        used = {}
        t,s = [],[]
        for n,(x,j) in enumerate(zip(map(int,tape),map(int,y))):
            if n:
                l,a = used.get(x,(base,x))
                constraints.append((l,len(events),a,j))
            else:
                base = len(events)
            if n<7:
                used[x] = len(events),j
                events.append((_features(t,s,x,j),t,s))
                t,s = t+[x],s+[j]
    constraints.sort(key=lambda p:p[1]-p[0])
    return events,constraints

def _plan(events):
    # Build categorical partitions of the observed events, plus binary predicates.
    cols = list(zip(*(f for f,t,s in events)))
    gates = []
    def add(cost,e,col,levels=2):
        if max(col)!=min(col) or cost==0:
            gates.append((cost,e,bytes(col),levels))
    add(0,[0,0,99],[0]*len(events),1)
    for i,col in enumerate(cols):
        cost = 2 if i<8 else 3 if i<17 or 22<=i<=32 else 4
        if max(col)==min(col): continue
        if max(col)<=1:
            add(cost,[i,1,1],col)
            continue
        if i in (1,2,4,5,8,9,10,12,20,21,32,44,46):
            add(cost+2,i,col,6 if i!=32 else 3)
        if i in (0,3,7,11,17,18,19,33,34,35,36,37,45) or i>=47:
            for m in range(2,7 if i in (0,3) else 5):
                add(cost+m-2,[i,3,m],[v%m for v in col],m)
                if m>=3:
                    for u in range(m):
                        add(cost+m-3,[i,10+m,u],
                            [v%m==u for v in col])
        for val in sorted(set(col)):
            if val<=7:
                add(cost+1,[i,0,val],[v==val for v in col])
                if 1<=val<=6:
                    add(cost,[i,1,val],[v>=val for v in col])
        if max(col)<=5 and i in (1,2,4,5,8,9,10,12,20,21,44):
            for mask in range(1,32):
                add(cost+(0 if mask in (24,10,21) else 2),
                    [i,2,mask],[(mask>>v)&1 for v in col])
    gates.sort(key=lambda p:p[0])
    return gates

# A component maps one old slot to one new slot. Propagate a known tool along
# an interval from both ends. A one-edge gap fixes a component bijectively.
def _solve(keys,k,cons,limit):
    size = 5*k
    budget = [limit]
    def search(f,b,clauses):
        if budget[0]<=0: return
        budget[0] -= 1
        while True:
            changed = False
            rem = []
            for l,r,a,z in clauses:
                while l<r:
                    v = f[keys[l]+a]
                    if v<0: break
                    a = v
                    l += 1
                if l==r:
                    if a!=z: return
                    continue
                while r>l+1:
                    v = b[keys[r-1]+z]
                    if v<0: break
                    z = v
                    r -= 1
                if r==l+1:
                    h = keys[l]
                    if b[h+z]>=0: return
                    f[h+a] = z
                    b[h+z] = a
                    changed = True
                else:
                    rem.append((l,r,a,z))
            if not rem:
                yield b
                return
            clauses = rem
            if not changed: break
        scores = {}
        for l,r,a,z in rem:
            h = keys[l]+a
            scores[h] = scores.get(h,0)+30//(r-l)
        h = max(scores,key=scores.get)
        a = h%5
        start = h-a
        for v in dict.fromkeys([PERM[i].index(a) for i in OPS[start//5%5]]+list(R)):
            if b[start+v]<0:
                ff,bb = f[:],b[:]
                ff[h],bb[start+v] = v,a
                yield from search(ff,bb,rem)
                if budget[0]<=0: break
    yield from search([-1]*size,[-1]*size,cons)

def _complete(b):
    slots = []
    for h in range(0,len(b),5):
        known = [(i,b[h+i]) for i in R if b[h+i]>=0]
        slots.append([p for p in PREF[h//5%5] if all(PERM[p][i]==v for i,v in known)])
    actions = [v[0] for v in slots]
    for j in R:
        fixed = Counter(v[0] for v in slots[j::5] if len(v)==1)
        for h in range(j,len(actions),5):
            for v,_ in fixed.most_common():
                if v in slots[h]:
                    actions[h] = v
                    break
    yield actions
    for h,v in enumerate(slots):
        if len(v)>1:
            a = actions[:]
            a[h] = next(x for x in v if x!=a[h])
            yield a

def _score(actions):
    # Sharing the same transformation across positions or states shortens the rule.
    score = 0
    for j in R:
        seen = set(actions[j::5])
        score += 2*(len(seen)-1)
        for code in seen:
            n = ORDER[j][code]
            score += 0 if n==0 else (1+n*.2 if n<len(set(OPS[j])) else 6)
    for i in range(0,len(actions),5):
        a,b = actions[i+3:i+5]
        if (a,b) in zip(OPS[3],OPS[4]):
            score -= .7
    return score

def _machines(events):
    for which in (1,0):
        paths = [s if which else t for f,t,s in events]
        for code in range(1,1024):
            if not code & 341: continue
            values = bytearray()
            for path in paths:
                state = 0
                for z in path:
                    state = (code >> (2*z+state))&1
                values.append(state)
            cost = 7-max(sum(((code>>(2*i))&3)==a for i in R) for a in range(4))*.6
            yield cost,[-1,which,code],bytes(values),2

def _count_gates(events):
    cols = list(zip(*(f for f,t,s in events)))
    for i in (0,3,7,11,13,14,15,16,19,43,45,*range(47,57)):
        for lim in range(2,min(5,max(cols[i]))+1):
            col = bytes(min(v,lim) for v in cols[i])
            yield 4+.4*lim,[i,4,lim],col,lim+1

def _tables(events,cons,gates):
    keys0 = [f[6] for f,t,s in events]
    seen = set()
    for cost,e,values,levels in gates:
        if values in seen: continue
        seen.add(values)
        keys = [(5*v+j)*5 for j,v in zip(keys0,values)]
        n = 0
        for b in _solve(keys,5*levels,cons,100 if levels>2 else 15):
            for actions in _complete(b):
                yield cost+_score(actions),[e,actions]
                n += 1
                if n>=8: break
            if n>=8: break

def _column(values):
    bits = 0
    for v in reversed(values):
        bits = (bits<<1)|v
    return bits

def _not(e):
    return [-4,e,0]

def _pairs(gates,n,depth):
    full = (1<<n)-1
    base = {}
    for cost,e,v,k in gates:
        if k==2 and cost<=depth:
            m = _column(v)
            base.setdefault(m,(e,cost))
            base.setdefault(m^full,(_not(e),cost+.2))
    return [(m,e,c) for m,(e,c) in base.items()]

# Retain all paths consistent with each order under a pair of elementary moves.
# Flags in don't-care positions are ignored, including positions with equal moves.
def _paths(rows,off,on):
    yes = no = 0
    joint = []
    for r,(t,y) in enumerate(rows):
        states = [(D,0)]
        mask = 0
        for i,z in enumerate(y[:-1]):
            j = int(z)
            x = t[i+1]
            k = int(y[i+1])
            options = [(off[j],0)]
            if on[j]!=off[j]:
                options.append((on[j],1<<i))
                mask |= 1<<i
            states = [(_apply(order,a),m|bit) for order,m in states
                      for a,bit in options if order[PERM[a][k]]==x]
            if not states: return
        possible = {m for order,m in states}
        pos,neg = mask,mask
        for m in possible:
            pos &= m
            neg &= ~m
        yes |= pos<<(r*7)
        no |= neg<<(r*7)
        if len(possible)<(1<<(mask^pos^neg).bit_count()):
            joint.append((r*7,mask,possible))
    return yes,no,joint

def _fitpairs(rows,base):
    for i in range(5):
        for h in range(i+1,len(OPS[0]) if i==0 else 7):
            for lo in (3,2,1,0):
                off = [OPS[j][i] if j>=lo else FRONT[j] for j in R]
                on = [OPS[j][h] if j>=lo else FRONT[j] for j in R]
                if lo<3 and off[lo]==on[lo]==FRONT[lo]: continue
                info = _paths(rows,off,on)
                if info is None: continue
                yes,no,joint = info
                if not yes or not no: continue
                cost = 3 + .3*(i+h) + .2*(3-lo)
                # Index by the required projections to avoid brute force XOR.
                index = {}
                for w,b,d in base:
                    index.setdefault(w&(yes|no),[]).append((w,b,d))
                found = set()
                for must,avoid,actions in ((yes,no,off+on),(no,yes,on+off)):
                    viable = [(v,a,c) for v,a,c in base if v&must==must]
                    for v,a,c in viable:
                        for w,b,d in viable:
                            if w>=v or v&w&avoid: continue
                            m = v&w
                            if m in found: continue
                            actual = m if must==yes else ~m
                            if any((actual>>r)&mask not in ok for r,mask,ok in joint): continue
                            found.add(m)
                            yield cost+c+d, [[-2,a,b],actions]
                            if len(found)>=48: break
                        if len(found)>=48: break
                for v,a,c in base:
                    for w,b,d in index.get((v&(yes|no))^yes,()):
                        if w>=v or v^w in found: continue
                        m = v^w
                        if any((m>>r)&mask not in ok for r,mask,ok in joint): continue
                        found.add(m)
                        yield cost+c+d+.3,[[-3,a,b],off+on]
                        if len(found)>=64: break
                    if len(found)>=64: break

def _cross(base,n):
    full = (1<<n)-1
    small = [(v,e,c) for v,e,c in base if c<3.3][:105]
    small.extend((v,e,c) for v,e,c in base if type(e) is list and e[1:]==[3,2] and c>3.3)
    seen = set()
    for i,(v,a,c) in enumerate(small):
        for w,b,d in small[:i]:
            for m,op in ((v&w,-2),(v^w,-3)):
                if m in seen or (full^m) in seen: continue
                if min(m.bit_count(),n-m.bit_count())<3: continue
                seen.add(m)
                yield c+d+1.5,[op,a,b],bytes((m>>j)&1 for j in range(n)),2

def _rank(models,events):
    seen = set()
    for score,model in sorted(models,key=lambda x:x[0]):
        e,actions = model
        gates = bytes(_value(e,f,t,s) for f,t,s in events)
        key = (gates,tuple(actions))
        if key in seen: continue
        seen.add(key)
        yield score,model

def _probes(n):
    for i in range(150):
        val = ((n-24)*30491 + i*124543 + 391) % 390625
        tape = ''
        for _ in range(8):
            tape += D[val%5]
            val //= 5
        yield tape
    for perm in PERM[72:]:
        cycle = ''.join(map(str,perm))
        yield cycle+cycle[:3]
        yield (cycle[:4]*2)

def _experiment(candidates,rows):
    primary = candidates[0]
    tests = list(_probes(len(rows)))
    if type(primary) is list and primary[0]=='rank':
        # Low-diversity probes separate long-run thresholds and saturation.
        for i in range(128):
            bits = '0'+format(i,'07b')
            tests.append(bits)
            if i%3==0:
                a = (i//3)%4+1
                tests.append(bits.replace('1',str(a)))
    predictions = [predict(primary,t) for t in tests]
    utility = [0.0]*len(tests)
    rival = [None]*len(tests)
    others = set()
    tried = 0
    for m in candidates[1:]:
        tried += 1
        if tried>45 or len(others)>=10: break
        if not all(predict(m,t)==y for t,y in rows): continue
        signature = tuple(predict(m,t) for t in tests[:36])
        if signature in others: continue
        pred = signature + tuple(predict(m,t) for t in tests[36:])
        if all(a==b for a,b in zip(pred,predictions)): continue
        others.add(signature)
        for j,(a,b) in enumerate(zip(predictions,pred)):
            if a!=b:
                utility[j] += (1+.05*sum(x!=y for x,y in zip(a,b)))/len(others)
                if rival[j] is None: rival[j] = m
    k = max(range(len(tests)),key=utility.__getitem__)
    return primary,rival[k] if rival[k] is not None else primary,tests[k]

def _extra(model,rows,events,gates):
    # Refine a learned partition only where its permutation still has two
    # unobserved entries. Try swapping those images in a smaller context.
    e,act = model
    free = {}
    for r,(tape,y) in enumerate(rows):
        order = D
        for i in range(7):
            h = r*7+i
            f,t,s = events[h]
            block = _value(e,f,t,s)*5+f[6]
            order = _apply(order,act[block])
            unused = [j for j,x in enumerate(order) if x not in tape[i+1:]]
            for a in unused:
                for b in unused:
                    if a<b:
                        free[block,a,b] = free.get((block,a,b),0)|(1<<h)
            free[block] = free.get(block,0)|(1<<h)
    best = []
    for m,g,c in _pairs(gates,len(events),3):
        for key,ok in free.items():
            if type(key) is int: continue
            h,a,b = key
            group = m & free[h]
            if group and not group&~ok:
                variant = act+act
                op = list(PERM[act[h]])
                op[a],op[b] = op[b],op[a]
                v = PERM.index(tuple(op))
                variant[len(act)+h] = v
                score = c+min(ORDER[h%5][v],15)*.15-.25*group.bit_count()
                best.append((score,[[-5,[e,len(act)//5],g],variant]))
    return [m for score,m in sorted(best,key=lambda x:x[0])[:6]]

def _fallback(rows,base):
    # Use forced event labels for a decision tree if no small expression fits.
    def grow(yes,no,depth):
        if not depth or not yes or not no:
            return [0,0,99] if no.bit_count()>=yes.bit_count() else [0,1,0]
        def impurity(p,n):
            a,b = p.bit_count(),n.bit_count()
            return (a*b)/(a+b) if a and b else 0
        def loss(entry):
            m,e,c = entry
            return impurity(yes&m,no&m)+impurity(yes&~m,no&~m)+.08*c
        m,e,_ = min(base,key=loss)
        if not (m&yes or m&no) or not (~m&yes or ~m&no):
            return [0,0,99] if no.bit_count()>=yes.bit_count() else [0,1,0]
        return [-6,e,[grow(yes&v,no&v,depth-1) for v in (~m,m)]]
    options = []
    for lo in (3,2,0):
        for k in range(1,len(OPS[0])):
            on = [OPS[j][k] if j>=lo else FRONT[j] for j in R]
            options.append([[0,0,99],on])
            info = _paths(rows,FRONT,on)
            if info and info[0] and info[1]:
                options.append([grow(*info[:2],4),list(FRONT)+on])
    def loss(m):
        wrong = 0
        for t,y in rows:
            a = predict(m,t)
            wrong += (a!=y)*3+sum(v!=w for v,w in zip(a,y))
        return wrong
    return sorted(options,key=loss)[:3]

def infer(rows):
    old = legacy.survivors(rows)
    proof = None if old else list(range(len(rows)))
    events,cons = _data(rows)
    gates = _plan(events)
    if not old:
        ranking = _rankings(rows)
        if not ranking:
            seeds = [['rank',0,0,0,0,0]]
            if len(rows)>24:
                seeds.extend(_rankings(rows[:24])[:4])
            ranking = [m for seed in seeds for m in _challenge(seed,rows)]
        if ranking:
            a,b,t = _experiment(ranking,rows)
            if a==b and len(a)==6:
                a,b,t = _experiment([a]+list(_challenge(a,rows)),rows)
            return proof,a,b,t
    good = list(_tables(events,cons,gates))
    if not old:
        good.extend(_tables(events,cons,_count_gates(events)))
        good.extend(_tables(events,cons,_machines(events)))
        base = _pairs(gates,len(events),6)
        good.extend(_fitpairs(rows,base))
        if not good or min(c for c,_ in good)>14:
            good.extend(_tables(events,cons,_cross(base,len(events))))
    candidates = old[:15]
    for score,m in _rank(good,events):
        if not candidates and not all(predict(m,t)==y for t,y in rows): continue
        candidates.append(m)
        if len(candidates)>=50: break
    if not candidates:
        candidates = _fallback(rows,base)
    a,b,test = _experiment(candidates,rows)
    if a==b and good:
        learned = next((m for m in candidates if type(m) is list),None)
        if learned:
            variants = _extra(learned,rows,events,gates)
            a,b,test = _experiment([a]+variants,rows)
    return proof,a,b,test
