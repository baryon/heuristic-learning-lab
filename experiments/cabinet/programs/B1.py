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


class Policy:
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
        m = max(1-max(r) for r in votes)
        loss = 1-row[guess]
        ask = False
        if left and t <= 68:
            if self.alarmed:
                ask = (info[z] + .75*loss > .55 - .069*left + 1.3/(73-t))
            else:
                ask = t <= 57 and m + .6*loss > .22 + .035*(3-left)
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
