D = range(5)
START = tuple(D)


def insert(i, j):
    # 从旧位置到新位置的映射
    a = list(D)
    a.insert(j, a.pop(i))
    return tuple(a.index(k) for k in D)


def swap(i, j):
    a = list(D)
    a[i], a[j] = a[j], a[i]
    return tuple(a)


def move(p, f):
    a, b, c, d, e = p
    return f[a], f[b], f[c], f[d], f[e]


class Policy:
    def __init__(self):
        self.rules = []
        self.mass = []

        def add(weight, row, tool=None):
            row = tuple(row)
            if tool is None:
                rule = (row,) * 5
            else:
                rule = tuple(row if x == tool else front for x in D)
            if rule not in self.rules:
                self.rules.append(rule)
                self.mass.append(weight)

        front = tuple(insert(i, 0) for i in D)
        add(0, front)
        add(8, [START] * 5)
        for j in range(1, 5):
            add(9, [insert(i, j) for i in D])
            add(5, [insert(i, max(0, i-j)) for i in D])
            add(4, [insert(i, min(i, j)) for i in D])
            add(2, [insert(i, min(4, i+j)) for i in D])
        for j in D:
            add(7 if j == 0 else 2, [swap(i, j) for i in D])
            add(1, [tuple((k-j) % 5 for k in D)] * 5)
        add(3, [tuple((k-i) % 5 for k in D) for i in D])
        add(2, [tuple(4-k for k in D)] * 5)
        add(2, [tuple(0 if k == i else 5-front[i][k] for k in D) for i in D])
        add(3, [tuple(i-k if k <= i else k for k in D) for i in D])
        for j in range(1, 5):
            add(2, [front[i] if i < j else swap(i, 0) for i in D])
            add(2, [front[i] if i < j else START for i in D])
        for j in D:
            for k in range(1, 5):
                add(0.6, [insert(i, k) if i == j else front[i] for i in D])
                add(0.4, [insert(i, k) for i in D], j)
            add(1, [START] * 5, j)
        total = sum(self.mass)
        self.mass = [w/total for w in self.mass]
        self.pool = {(0, START): 1.0}
        self.base = START
        self.alarm = False
        self.freq = [0.0] * 5
        self.steps = 0

    def decide(self, x, t, left):
        pred = [[0.0] * 5 for _ in D]
        for (_, p), w in self.pool.items():
            for k in D:
                pred[k][p[k]] += w
        certainty = [max(row) for row in pred]
        score = certainty[x]
        guess = pred[x].index(score)
        z = certainty.index(min(certainty))
        if not left or certainty[z] > 0.92:
            return guess, False, z

        # 同时考虑实验会改变柜内顺序，以及普通操作也可能收到反馈。
        freq = [a + 1 for a in self.freq]
        norm = sum(freq)
        best = -1
        for a in D:
            grouped = [[[0.0]*5 for _ in D] for _ in D]
            total = [[0.0]*5 for _ in D]
            for (r, p), w in self.pool.items():
                i = p[a]
                f = self.rules[r][a][i]
                part = grouped[i]
                for k in D:
                    j = f[p[k]]
                    part[k][j] += w
                    if a == x:
                        total[k][j] += w
            seen = sum(freq[k]*max(part[k]) for part in grouped for k in D)/norm
            if a == x:
                unseen = sum(freq[k]*max(total[k]) for k in D)/norm
                normal = (seen + 5*unseen)/6
            utility = seen + 0.07*(1-certainty[a])
            if utility > best:
                best, z = utility, a
        gain = (best - normal)*min(72-t, 6)
        ask = gain > score + (3-left)*0.09
        return guess, ask, z

    def observe(self, x, probe, value):
        a = x if probe is None else probe
        signal = not self.alarm and value is not None and self.base[a] != value
        self.alarm |= signal
        self.base = move(self.base, self.rules[0][a][self.base[a]])
        self.steps += 1
        self.freq = [v*0.91 + (k == x) for k, v in enumerate(self.freq)]
        valid = self.pool
        if value is not None:
            valid = {key:w for key,w in valid.items() if key[1][a] == value}
        if not valid:
            # 假设集耗尽，从修正过的位置重新分配权重。
            _, p = max(self.pool, key=self.pool.get)
            p = move(p, swap(p[a], value))
            valid = {(r, p): w for r,w in enumerate(self.mass) if r}
            valid[0, p] = 0.15

        next_pool = {}

        def put(r, p, w):
            q = move(p, self.rules[r][a][p[a]])
            key = r, q
            next_pool[key] = next_pool.get(key, 0) + w

        drift = 0.0 if self.steps == 1 else 0.022
        main = max(valid, key=valid.get)
        for (r,p), w in valid.items():
            rate = drift if r == 0 else (0.004 if self.alarm and (r,p) == main else 0)
            put(r, p, w*(1-rate))
            if rate:
                for s in range(1, len(self.rules)):
                    put(s, p, w*rate*self.mass[s]*(0.8 if r else 1))
                if r:
                    put(0, p, w*rate*0.2)
        if len(next_pool) > 320:
            keep = sorted(next_pool, key=next_pool.get, reverse=True)[:320]
            next_pool = {k:next_pool[k] for k in keep}
        norm = sum(next_pool.values())
        self.pool = {k:w/norm for k,w in next_pool.items()}
        return signal
