_MN = 14400
_MR = range(120)
_ML = (1., 1/176, 0., 0., 0.)
_MS = tuple(tuple(Ix[tuple(p[k if k!=a and k!=b else b if k==a else a]
                                for k in range(5))]
                  for a in range(5) for b in range(a)) for p in P)


def _mnext(s,r,i,j):
    return (K[r] if r<3 else T[i if r==3 else j])[s]


# 先按第一条用到的未知排列分组，尚未涉及第二条时可整行填值。
@lru_cache(maxsize=256)
def _mevidence(tape,slots):
    s = err = 0
    for k,a in enumerate(tape):
        r = P[s][a]
        err += r != slots[k]
        if r >= 3:
            break
        s = K[r][s]
    if k==3:
        return None
    out = []
    a = tape[k+1]
    for i in _MR:
        t = T[i][s]
        x = P[t][a]
        e = err + (x!=slots[k+1])
        if e>=2 or k==2:
            out.extend([_ML[e]]*120)
        elif x==7-r:
            for j in _MR:
                u = T[j][t]
                y = P[u][tape[k+2]]
                b = e+(y!=slots[k+2])
                if k==0:
                    v = (K[y] if y<3 else T[i if y==r else j])[u]
                    b += P[v][tape[3]]!=slots[3]
                out.append(_ML[b])
        else:
            u = (K[x] if x<3 else T[i])[t]
            y = P[u][tape[k+2]]
            b = e+(y!=slots[k+2])
            if k==0 and y==7-r:
                out.extend(_ML[b+(P[tj[u]][tape[3]]!=slots[3])] for tj in T)
            else:
                if k==0:
                    v = (K[y] if y<3 else T[i])[u]
                    b += P[v][tape[3]]!=slots[3]
                out.extend([_ML[b]]*120)
    if r==4:
        out = [z for j in _MR for z in out[j::120]]
    return tuple(out)


def _marg(w):
    rows = [sum(w[i:i+120]) for i in range(0,_MN,120)]
    cols = [sum(w[j::120]) for j in _MR]
    return rows,cols


def _mcertain(w):
    h = max(w)
    return h/sum(w),w.index(h)


def _mentry(weights):
    return sum(-p*log(p) for p in weights if p>0)


def _mchoice(w):
    h,idx = _mcertain(w)
    if h>.50:
        return idx
    # 按每个工具可能的目标位置计算一致性，并给整条规则命中加权。
    marginal = _marg(w)
    result = []
    for v in marginal:
        m = [[0.]*5 for a in range(5)]
        for p,x in zip(P,v):
            if x:
                for i,a in enumerate(p):
                    m[i][a] += x
        q = [sum(m[i][a] for i,a in enumerate(p)) + 1.5*x
             for p,x in zip(P,v)]
        result.append(q)
    a,b = result
    guess = a.index(max(a))*120+b.index(max(b))
    if w[guess]:
        return guess
    return max((i for i,x in enumerate(w) if x),
               key=lambda i:a[i//120]+b[i%120]+w[i])


class Monitor:
    def __init__(self,initial):
        i,j = Ix[tuple(map(int,initial[:5]))],Ix[tuple(map(int,initial[5:]))]
        self.old = self.initial = 120*i+j
        self.w = [0.]*_MN
        self.w[self.old] = 1.
        self.last = 0
        self.test = None

    def _observe(self,day,e):
        gap = day-self.last
        self.last = day
        rate = 1-.945**gap
        # 混合沿用、两条任意变更、单条任意变更、单条换位和恢复初始设置。
        prior = .40*rate/_MN
        w = [(1-rate)*x+prior for x in self.w]
        i,j = divmod(self.old,120)
        for k in _MR:
            w[k*120+j] += .32*rate/240
            w[120*i+k] += .32*rate/240
        for k in _MS[i]:
            w[k*120+j] += .22*rate/20
        for k in _MS[j]:
            w[120*i+k] += .22*rate/20
        w[self.initial] += .06*rate
        w = [x*f for x,f in zip(w,e)]
        total = sum(w)
        if total:
            self.w = [x/total for x in w]

    def _start(self,day,left):
        if day>=18 or left<2:
            return False
        # 当前规则不占优势时才考虑重启。末期和额度不足时更保守。
        h = max(self.w)
        if h > .39-.10*(day>=16)-.12*(left<6):
            return False
        if h>.17 and left<3:
            return False
        return True

    def _finish(self):
        self.test = None
        self.old = _mchoice(self.w)
        i,j = divmod(self.old,120)
        return ''.join(map(str,P[i]+P[j]))

    def act(self,day,tape,slots,history,left):
        if not history:
            e = _mevidence(tuple(map(int,tape)),tuple(map(int,slots)))
            if e is None:
                return self._finish()
            self._observe(day,e)
            if not self._start(day,left):
                return self._finish()
            self.test = [(z,0) for z,w in enumerate(self.w) if w]
        else:
            a,r = history[-1]
            self.test = [(z,0 if len(history)==8 else _mnext(s,r,z//120,z%120))
                         for z,s in self.test if P[s][a]==r]
            w = [0.]*_MN
            total = sum(self.w[z] for z,s in self.test)
            if total:
                for z,s in self.test:
                    w[z] = self.w[z]/total
                self.w = w
            if (not self.test or not left or len(history)>=16 or
                max(self.w)>.82-.10*(day>=14)-.08*(left<4)):
                return self._finish()

        # 比较每件工具的读数熵。若柜序已知，优先触发较不确定的那条规则。
        bins = [[0.]*5 for a in range(5)]
        for z,s in self.test:
            for a,r in enumerate(P[s]):
                bins[a][r] += self.w[z]
        scores = [_mentry(v) for v in bins]
        best = max(scores)
        if best<1.e-8:
            if left<2 or len(history) in (7,15):
                return self._finish()
            m,n = _marg(self.w)
            target = 3 if _mentry(m)>=_mentry(n) else 4
            return P[self.test[0][1]].index(target)
        return scores.index(best)

