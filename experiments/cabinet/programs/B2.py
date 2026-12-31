from itertools import permutations


def rules():
    a = {}

    def put(f, w):
        m = tuple(f(x, p) for x in range(5) for p in range(5))
        a[m] = a.get(m, 0) + w

    put(lambda x, p: p, 6)
    put(lambda x, p: 5, 9)
    put(lambda x, p: 9, 3)
    put(lambda x, p: 10, 3)
    put(lambda x, p: 11, 2)
    put(lambda x, p: 12, 2)
    put(lambda x, p: x, 1)
    for k in range(1, 5):
        put(lambda x, p: k, [0, 11, 5, 3, 12][k])
        put(lambda x, p: (p+k) % 5, 1)
    for k in range(1, 4):
        put(lambda x, p: max(0, p-k), [0, 13, 8, 3][k])
        put(lambda x, p: min(4, p+k), 4/k)
        put(lambda x, p: min(p, k), 3/k)
    for i in range(5):
        for k in range(1, 5):
            put(lambda x, p: k if p == i else 0, 1)
            put(lambda x, p: k if x == i else 0, .6)
        put(lambda x, p: p if x == i else 0, .8)
    total = sum(a.values())
    return [(m, w/total) for m, w in a.items()]


class Backup:
    def __init__(self):
        self.base = tuple(range(5))
        self.t = 0
        self.alarmed = False
        self.orig = 1.
        self.filters = [(m, w, {}) for m, w in rules()]
        self.moves = {}
        for s in permutations(range(5)):
            for p in range(5):
                y = s[p:p+1]
                tail = s[:p] + s[p+1:]
                options = [tail[:k] + y + tail[k:] for k in range(5)]
                for k in range(5):
                    u = list(s)
                    u[p], u[k] = u[k], u[p]
                    options.append(tuple(u))
                options.extend((s[p:]+s[:p], s[p+1:]+s[:p+1], y+tail[::-1]))
                self.moves[s, p] = options

    def decide(self, x, t, left):
        orders = {self.base: self.orig}
        for _, _, d in self.filters:
            for s, w in d.items():
                orders[s] = orders.get(s, 0.) + w
        votes = [[0.]*5 for _ in range(5)]
        for s, w in orders.items():
            for i, y in enumerate(s):
                votes[y][i] += w
        row = votes[x]
        guess = row.index(max(row))
        # 用两个独立候选状态对此工具给出不同读数的概率衡量实验区分度
        info = [1-sum(v*v for v in r) for r in votes]
        z = max(range(5), key=info.__getitem__)
        loss = 1-row[guess]
        ask = (left>0 and t<=68 and
               info[z] + .75*loss > .55 - .069*left + 1.3/(73-t))
        return guess, ask, z

    def observe(self, x, probe, value):
        y = x if probe is None else probe
        p = self.base.index(y)
        seen = value is not None
        alarm = not self.alarmed and seen and p != value
        self.alarmed |= alarm
        if self.alarmed:
            self.orig = 0.
        # 假定初始设置在每次取件后放回前有一定机会改成其他规则
        mass = self.orig * (.002 if self.t < 4 else .016)
        self.orig -= mass
        self.t += 1
        updated = []
        total = self.orig
        for model, prior, states in self.filters:
            new = {}
            if mass:
                states[self.base] = states.get(self.base, 0.) + mass * prior
            for s, w in states.items():
                i = s.index(y)
                if seen and i != value:
                    # 保留少数修复过的状态，以便所有候选均失配时继续预测
                    w *= .002
                    s = self.moves[s, i][value]
                    i = value
                dest = self.moves[s, i][model[5*y+i]]
                new[dest] = new.get(dest, 0.) + w
            if len(new) > 12:
                new = {s:new[s] for s in sorted(new, key=new.get, reverse=True)[:12]}
            total += sum(new.values())
            updated.append((model, prior, new))
        self.base = self.moves[self.base, p][0]
        if not total:
            total = 1.
            for m, w, d in updated:
                s = self.moves[self.base, 0][value]
                d[self.moves[s, value][m[5*y+value]]] = w
        self.orig /= total
        for _, _, states in updated:
            for s in list(states):
                states[s] /= total
                if states[s] < 1e-12:
                    del states[s]
        self.filters = updated
        return alarm


class Endgame:
    # 交换后相当于全体候选中对调两个工具的名字，故用固定列记录位置
    def __init__(self, orders):
        self.names = list(range(5))
        self.weights = tuple(orders.values())
        self.cols = [tuple(s.index(x) for s in orders) for x in range(5)]
        self.node = tuple(range(len(orders)))
        self.groups = {}
        self.cache = {}

    def split(self, node):
        if node not in self.groups:
            mass = sum(self.weights[i] for i in node)
            parts, err, pred = [], [], []
            for col in self.cols:
                bins = {}
                for i in node:
                    bins.setdefault(col[i], []).append(i)
                parts.append(tuple(tuple(v) for v in bins.values()))
                totals = {k:sum(self.weights[i] for i in v) for k,v in bins.items()}
                pred.append(max(totals,key=totals.get))
                err.append(mass - max(totals.values()))
            self.groups[node] = mass, parts, err, pred
        return self.groups[node]

    def cost(self, node, n, b):
        # 损失为错单或放弃的订单数，按尚存的原始权重计
        if n == 0 or len(node) < 2:
            return 0., 0, [False]*5
        key = node, n, b
        if key in self.cache:
            return self.cache[key]
        mass, parts, err, pred = self.split(node)
        later = self.cost(node,n-1,b)[0]
        normal, query = [], []
        for e, children in zip(err,parts):
            feedback = sum(self.cost(c,n-1,b)[0] for c in children)
            normal.append(e+(5*later+feedback)/6)
            if b:
                query.append(mass + sum(self.cost(c,n-1,b-1)[0] for c in children))
        best = min(query) if b else float('inf')
        z = min(range(5),key=lambda i:(query[i],-err[i])) if b else err.index(max(err))
        value = sum(min(best,q) for q in normal)/5
        result = value,z,[best+1e-10<q for q in normal]
        self.cache[key] = result
        return result

    def decide(self,x,t,b):
        _,_,_,pred = self.split(self.node)
        _,z,ask = self.cost(self.node,73-t,b)
        k = self.names[x]
        return pred[k],ask[k],self.names.index(z)

    def observe(self,y,v,front):
        if v is not None:
            col = self.cols[self.names[y]]
            self.node = tuple(i for i in self.node if col[i] == v)
        self.names[y],self.names[front] = self.names[front],self.names[y]


class Policy(Backup):
    def __init__(self):
        super().__init__()
        self.live = {}
        self.change = [0.] + [.004 if t<8 else .035 if t<=24 else
                              .018 if t<=40 else .005 for t in range(1,73)]
        self.remaining = 1. + sum(self.change)
        self.end = None

    def decide(self,x,t,left):
        if self.alarmed:
            if self.end.node:
                return self.end.decide(x,t,left)
            return super().decide(x,t,left)
        total = self.remaining + sum(self.live.values())
        odds = [0.]*5
        for s,w in self.live.items():
            for p,k in enumerate(s):
                if self.base[p]!=k:
                    odds[k]+=w/total
        z = max(range(5), key=odds.__getitem__)
        ask = (left>0 and t<=61 and
               odds[z]+.25*odds[x] > .225 + .03*(3-left) + .65/(73-t))
        return self.base.index(x),ask,z

    def observe(self,x,probe,value):
        y = x if probe is None else probe
        s = self.base
        alarm = super().observe(x,probe,value)
        if self.end is not None:
            self.end.observe(y,value,s[0])
        else:
            updated = {}
            for u,w in self.live.items():
                p = u.index(y)
                if value is None or p==value:
                    h = self.moves[u,p][5]
                    updated[h] = updated.get(h,0.) + w
            if alarm:
                self.end = Endgame(updated)
            else:
                w = self.change[self.t]
                self.remaining -= w
                h = self.moves[s,s.index(y)][5]
                updated[h] = updated.get(h,0.) + w
            self.live = updated
        return alarm
