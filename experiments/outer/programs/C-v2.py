def _old(x):
    a, b, c, d = x
    return (a + (b & 2) + c) & 3


def _rules(x, f):
    # 候选均表示相对原公式的模四差值。
    a, b, c, d = x
    gate = (a & 2) * (c & 1)
    out = [0, gate, 1, 2, 3, (d - c) & 3, (d - a) & 3,
           (b - (b & 2)) & 3, ((d ^ b) & 2)]
    for v in x:
        for mask in range(1, 15):
            if (1 << v) & mask:
                out.extend((1, 2, 3))
            else:
                out.extend((0, 0, 0))
    left = [i*a + j*b for i in range(4) for j in range(4)]
    right = [i*c + j*d for i in range(4) for j in range(4)]
    out.extend([(u + v) & 3 for u in left for v in right])
    out.extend([(u + v - f) & 3 for u in left for v in right])
    return out


def _keys(x, f):
    a, b, c, d = x
    return [a, b, c, d, f, a*4+b, a*4+c, a*4+d, b*4+c,
            b*4+d, c*4+d, x]


class Policy:
    def __init__(self):
        # 每次重新分配权重都允许回到旧规则。
        self.prior = ([.4, .4] + [.01]*3 + [.01]*4 + [.04/168]*168
                      + [.025/256]*512 + [.04/24]*24)
        self.w = [p*.05 for p in self.prior]
        self.w[0] += .95
        self.tables = [{} for _ in range(24)]
        self.t = 0
        self.stat = [0.0]*4
        self.adapt = 1.0
        self.gate_sum = 0.0
        self.alarmed = False

    def act(self, x):
        f = _old(x)
        self.f = f
        self.pred = _rules(x, f)
        mass = [0.0]*4
        for r, w in zip(self.pred, self.w):
            mass[r] += w
        keys = _keys(x, f)
        self.cells = []
        for i, (table, k) in enumerate(zip(self.tables, keys+keys)):
            val, last = table.get(k, ([.25]*4, self.t))
            keep = .985 ** (self.t-last)
            p = [keep*v + (1-keep)*.25 for v in val]
            shift = 0 if i < 12 else f
            self.cells.append((k, p, shift))
            for j in range(4):
                mass[(j-shift) & 3] += self.w[len(self.pred)+i]*p[j]
        self.q = mass[0]/32 + (1-mass[0])*95/96
        return (mass.index(max(mass)) + f) & 3

    def observe(self, x, y):
        self.t += 1
        e = (y-self.f) & 3
        # 追踪修订式相对原式的似然比，起点取全流均匀分布。
        alarm = False
        if not self.alarmed:
            ratio = 1.0
            if self.pred[1]:
                if e == 2:
                    ratio = 93
                elif e == 0:
                    ratio = 1/93
            self.gate_sum = (self.gate_sum + 1)*ratio
            gate_score = (self.gate_sum + 128-self.t)/128
            for i, q in enumerate((.18, .42, .68, 31/32)):
                ratio = 32*q if e else (1-q)*32/31
                self.stat[i] = (self.stat[i]+1)*ratio
            self.adapt *= 32*self.q if e else (1-self.q)*32/31
            score = (sum(self.stat)/128+4*(1-self.t/128)+self.adapt)/5
            if .8*gate_score + .2*score >= 50:
                self.alarmed = alarm = True

        # 将命中与失配的似然比取为93。
        w = [p*93 if r == e else p for r, p in zip(self.pred, self.w)]
        for i, (k, p, shift) in enumerate(self.cells):
            j = (e+shift) & 3
            z = 1 + 92*p[j]
            w.append(self.w[len(w)]*z)
            p[j] *= 93
            self.tables[i][k] = ([v/z for v in p], self.t)
        scale = (63/64)/sum(w)
        self.w = [scale*v + p/64 for v, p in zip(w, self.prior)]
        return alarm
