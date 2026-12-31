from math import log as _mlog
from functools import lru_cache as _memo

_pairs = tuple((p,q) for p in range(120) for q in range(120))

def _rule(pair):
    p,q = pair
    return ''.join(map(str, P[p]+P[q]))

def _next(i,p,q,y):
    perm = p if y == 3 else q if y == 4 else KNOWN[y]
    return COM[i][perm]

@_memo(320)
def _classes(y, tail):
    # 以第一次触发未知重排时的柜序为局部编号。
    actions = [POS[x] for x in tail]
    groups = [[] for _ in range(5**len(tail))]
    for pair in _pairs:
        p,q = pair
        i = pair[y-3]
        k = 0
        for pos in actions:
            z = pos[i]
            k = 5*k+z
            i = _next(i,p,q,z)
        groups[k].append(pair)
    return groups

def _decode(tape,slots):
    i = errors = 0
    for j,x in enumerate(map(int,tape)):
        y = POS[x][i]
        errors += int(slots[j]) != y
        if j == 3:
            return None
        if y < 3:
            i = COM[i][KNOWN[y]]
            continue
        tail = tuple(POS[int(a)][i] for a in tape[j+1:])
        groups = _classes(y,tail)
        v = int(slots[j+1:],5)
        yieldable = [(groups[v],176)]
        if not errors:
            f = 1
            for a in slots[:j:-1]:
                for b in range(5):
                    if b != int(a):
                        yieldable.append((groups[v+(b-int(a))*f],1))
                f *= 5
        return yieldable

@_memo(120)
def _swaps(i):
    result = []
    for a in range(5):
        for b in range(a):
            p = list(P[i])
            p[a],p[b] = p[b],p[a]
            result.append(INDEX[tuple(p)])
    return tuple(result)

def _predict(weights,anchor,initial,elapsed,groups):
    # 只在出现可能提供信息的日志时引入这段时间的变更先验。
    h = 1 - .955**min(5,elapsed)
    p0,q0 = anchor
    spike = {k:v*(1-h) for k,v in weights.items() if v>1e-10}
    def add(pair,amount):
        spike[pair] = spike.get(pair,0)+amount*h
    add(initial,.06)
    add((q0,p0),.03)
    add((p0,p0),.01)
    add((q0,q0),.01)
    for i in _swaps(p0):
        add((i,q0),.006)
    for i in _swaps(q0):
        add((p0,i),.006)
    broad = h*.37/14400
    narrow = h*.20/120
    out = {}
    for members,like in groups:
        for k in members:
            a,b = k
            v = spike.get(k,0)+broad
            if a == p0:
                v += narrow
            if b == q0:
                v += narrow
            out[k] = v*like
    return out

def _gain(mass,total):
    # 五个工具中，哪一个最能分开下一步可能的柜序。
    if len(mass) < 2:
        return 0
    best = 0
    for a in POS:
        c = [0.]*5
        for i,w in mass.items():
            c[a[i]] += w
        best = max(best,total-sum(u*u for u in c)/total)
    return best

def _probe(states,t,left):
    choices = range(5)
    if t in (0,8):
        choices = (3,4)
    best = (-1,0)
    for x in choices:
        a = POS[x]
        c = [0.]*5
        bins = [{} for _ in range(5)]
        for (p,q),w,i in states:
            y = a[i]
            c[y] += w
            d = bins[y]
            z = _next(i,p,q,y)
            d[z] = d.get(z,0)+w
        now = 1-sum(v*v for v in c)
        future = 0
        if t not in (7,15) and left > 1:
            future = sum(_gain(d,v) for d,v in zip(bins,c) if v)
        best = max(best,(now+.37*future,x))
    return best

class Monitor:
    def __init__(self, initial):
        self.initial = INDEX[tuple(map(int,initial[:5]))],INDEX[tuple(map(int,initial[5:]))]
        self.weights = {self.initial:1.}
        self.mode = self.initial
        self.last = 0
        self.informative = set()

    def act(self, day, tape, slots, history, left):
        t = len(history)
        if not t:
            self.states = None
            groups = _decode(tape,slots)
            if groups is not None:
                self.informative.add(tape)
            audit = day == 11 and len(self.informative) < 3 and left >= 6
            if groups is None and not audit:
                return _rule(self.mode)
            old = self.mode
            elapsed = max(5 if audit else 1,day-self.last)
            scores = _predict(self.weights,old,self.initial,elapsed,groups or [(_pairs,1)])
            self.last = day
        else:
            x,y = history[-1]
            a = POS[x]
            self.states = [(k,w,0 if t == 8 else _next(i,k[0],k[1],y))
                           for k,w,i in self.states if a[i] == y]
            scores = {k:w for k,w,i in self.states}

        total = sum(scores.values())
        if not total:
            return _rule(self.mode)
        self.mode = k = max(scores,key=scores.get)
        self.weights = {s:w/total for s,w in scores.items()}
        answer = _rule(k)
        conf = self.weights[k]
        if left == 0 or t == 16 or conf > .965:
            return answer
        if t in (0,8) and left < 2:
            return answer
        if not t and not audit and self.weights.get(old,0) > .61:
            return answer
        if not t:
            self.states = [(s,w,0) for s,w in self.weights.items()]
        else:
            self.states = [(s,w/total,i) for s,w,i in self.states]
        p,q = k
        diff = entropy = 0.
        for (a,b),w,i in self.states:
            diff += w*((a != p)+(b != q))
            entropy -= w*_mlog(w)
        loss = 1.1*(1-conf)+1.43*diff
        horizon = min(7,1+.78*(20-day))
        need = max(1., .77*entropy + (t in (0,8)))
        if loss*horizon < need*1.1:
            return answer
        gain,x = _probe(self.states,t,left)
        if gain < .0001 and (t == 15 or left == 1 or (t == 7 and left < 4)):
            return answer
        return x

