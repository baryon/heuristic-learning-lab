D = range(5)
START = tuple(D)


def insert(i, j):
    p = list(D)
    p.insert(j, p.pop(i))
    return tuple(p.index(k) for k in D)


def swap(i, j=0):
    p = list(D)
    p[i], p[j] = p[j], p[i]
    return tuple(p)


FRONT = tuple(insert(i, 0) for i in D)
SWAP = tuple(swap(i) for i in D)


def move(p, rule, a):
    f = rule[p[a]]
    i, j, k, m, n = p
    return f[i], f[j], f[k], f[m], f[n]


def prior(t):
    # 首次改变放回操作的无条件概率。剩余质量留给全班稳定。
    if t < 2:
        return 0.0
    if t < 10:
        return 0.001
    if t <= 22:
        return 0.018
    if t <= 40:
        return 0.011
    return 0.003 if t <= 55 else 0.0005


class Policy:
    def __init__(self):
        self.base = START
        self.stable = 1.0
        self.changed = {}
        self.log = []
        self.alt = {}
        self.freq = [0.0]*5

    def decide(self, x, t, left):
        if self.alt:
            return self.backup(x, t, left)
        if not self.changed:
            return self.base[x], False, self.base.index(4)
        if not self.stable and len(self.changed) == 1:
            return next(iter(self.changed))[x], False, self.base.index(4)

        # 每种排列按工具编号给出位置。两条规则都会把刚取的工具置首。
        total = self.stable + sum(self.changed.values())
        pred = [[0.0]*5 for k in D]
        if self.stable:
            for k in D:
                pred[k][self.base[k]] = self.stable
        for p, w in self.changed.items():
            for k in D:
                pred[k][p[k]] += w
        certainty = [max(row)/total for row in pred]
        guess = pred[x].index(max(pred[x]))
        if not left:
            return guess, False, certainty.index(min(certainty))

        # 优先发现偏离基线的读数，同时区分不同切换时刻带来的排列。
        def value(k):
            error = 1-certainty[k]
            split = 1-sum((w/total)**2 for w in pred[k])
            return 0.72*error + 0.20*split

        info = [value(k) for k in D]
        z = info.index(max(info))
        # 用剩余步数和订单差异估计等到自然反馈前可能损失的机会。
        denom = 1.5 + sum(self.freq)
        diff = 1 - sum(((f+0.3)/denom)**2 for f in self.freq)
        horizon = 6*(1-(1-diff/8)**(72-t))
        gain = horizon*(info[z]-info[x]/6)
        cost = certainty[x] + 0.12*(3-left)
        if self.stable:
            cost += 0.1
        elif certainty[x] > 0.999:
            cost += 0.6
        return guess, gain > cost, z

    def observe(self, x, probe, value):
        a = x if probe is None else probe
        first = bool(self.stable and value is not None and self.base[a] != value)
        self.log.append((a, value, self.base))
        self.freq = [v*0.91 + (k == x) for k,v in enumerate(self.freq)]
        self.base = move(self.base, FRONT, a)
        if self.alt:
            self.advance_alt(a, value)
            return first

        nxt = {}
        for p, w in self.changed.items():
            if value is None or p[a] == value:
                q = move(p, SWAP, a)
                nxt[q] = nxt.get(q, 0) + w
        if first:
            self.stable = 0.0
        if self.stable:
            w = prior(len(self.log))
            if w:
                self.stable -= w
                q = move(self.log[-1][2], SWAP, a)
                nxt[q] = nxt.get(q, 0) + w
        if not self.stable and not nxt:
            self.rebuild()
        self.changed = nxt
        return first

    def rebuild(self):
        # 仅在所有一次互换解释落空时，按实际动作和回传重放其他规则。
        rules = [(START,)*5, tuple(swap(i, 4) for i in D)]
        for j in range(1, 5):
            rules.append(tuple(insert(i, j) for i in D))
            rules.append(tuple(insert(i, max(0, i-j)) for i in D))
            rules.append(tuple(insert(i, min(i, j)) for i in D))
            rules.append(tuple(insert(i, min(i+j, 4)) for i in D))
            rules.append(tuple(FRONT[i] if i < j else SWAP[i] for i in D))
            rules.append(tuple(FRONT[i] if i < j else START for i in D))
        rules = list(dict.fromkeys(rules))
        for t, (a, v, base) in enumerate(self.log, 1):
            if v is not None and base[a] != v:
                break
            if t < 2:
                continue
            for r in rules:
                p = move(base, r, a)
                for b, y, _ in self.log[t:]:
                    if y is not None and p[b] != y:
                        break
                    p = move(p, r, b)
                else:
                    self.alt[r,p] = self.alt.get((r,p), 0) + prior(t)
        if not self.alt:
            # 多次改变或未收录的设置。按最近一次实测修正排列再推演。
            a, v, p = self.log[-1]
            p = move(p, (swap(p[a], v),)*5, a)
            for r in (FRONT, SWAP, (START,)*5):
                self.alt[r, move(p, r, a)] = 1.0

    def advance_alt(self, a, value):
        nxt = {}
        for (r,p), w in self.alt.items():
            if value is None or p[a] == value:
                q = move(p, r, a)
                nxt[r,q] = nxt.get((r,q), 0) + w
        if not nxt:
            r, p = max(self.alt, key=self.alt.get)
            p = move(p, (swap(p[a], value),)*5, a)
            for rule in (r, FRONT, SWAP, (START,)*5):
                nxt[rule, move(p, rule, a)] = 1.0
        self.alt = nxt

    def backup(self, x, t, left):
        pred = [[0.0]*5 for _ in D]
        for (_,p), w in self.alt.items():
            for k in D:
                pred[k][p[k]] += w
        high = [max(row) for row in pred]
        z = high.index(min(high))
        gain = min(72-t, 5)*(sum(self.alt.values())-high[z])
        return pred[x].index(high[x]), bool(left and gain > high[x]), z
