class Policy:
    def __init__(self, dense):
        self.rate = 1.0 if dense else 0.125
        self.alarm = False
        self.errors = 0
        self.full = (1 << 64) - 1
        bits = [sum(1 << j for j in range(64) if (j >> k) & 1)
                for k in range(6)]
        known = bits[5] & bits[0]
        # A rule adds its offset exactly on its 64-bit mask.
        self.mask = [0, known]
        self.shift = [0, 2]
        self.prior = [0., 0.]
        others = [(self.full, 0.05)]
        for k, a in enumerate(bits):
            for m in (a, self.full ^ a):
                others.append((m, 0.30 / 12))
                for b in bits[:k]:
                    others.extend(((m & b, 0.65 / 60),
                                   (m & ~b, 0.65 / 60)))
        for mask, mass in others:
            for delta, prob in ((2, 0.70), (1, 0.15), (3, 0.15)):
                if mask == known and delta == 2:
                    continue
                self.mask.append(mask)
                self.shift.append(delta)
                self.prior.append(mass * prob)
        total = sum(self.prior)
        self.prior = [w / total for w in self.prior]
        self.w = [1.0] + [0.0] * (len(self.mask) - 1)
        self.plan()

    def hazards(self, t):
        # Probabilities of an onset or a recovery upon entering step t.
        h = (.002 if t < 12 else .022 if t < 16 else .057 if t < 23
             else .086 if t < 28 else .015 if t < 33 else .006 if t < 39
             else .002)
        r = (.003 if t < 36 else .017 if t < 42 else .032 if t < 48
             else .038 if t < 53 else .014 if t < 61 else .004)
        return h, r

    def plan(self):
        # Expected future regret before seeing x, binary approximation.
        # Grid interpolation is shared by the five possible budgets.
        n = 40
        self.n = n
        self.table = {}
        future = [[0.] * (n+1) for b in range(5)]
        for t in range(96, 0, -1):
            h, r = self.hazards(t+1)
            edges = []
            for i in range(n+1):
                p = i/n
                a, b = (93-92*p)/96, (1+92*p)/96
                row = []
                for prob in (p, p/(96*a), 93*p/(96*b)):
                    pos = n * (h + prob*(1-h-r))
                    j = int(pos)
                    row.extend((j, pos-j))
                edges.append((p, min(p,1-p), a, b, *row))
            cur = []
            prev = None
            for left, v in enumerate(future):
                vals, margins, continuation = [], [], []
                for p, loss, a, b, j, f, k, g, l, u in edges:
                    stay = v[j] + f*(v[j+1]-v[j])
                    continuation.append(stay)
                    low = v[k] + g*(v[k+1]-v[k])
                    high = v[l] + u*(v[l+1]-v[l])
                    skip = stay + loss + self.rate*(a*(low-stay)+b*(high-stay))
                    ask = 93/92 + prev[0]*(1-p) + prev[-1]*p if left else 100.
                    vals.append(.75*min(stay,ask) + .25*min(skip,ask))
                    margins.append((stay-ask, skip-ask))
                cur.append(vals)
                prev = continuation
                self.table[t,left] = margins
            future = cur

    def index(self, x):
        return 16 * x[0] + 4 * x[1] + x[2]

    def base(self, x):
        return (x[0] + x[2] + (x[1] & 2)) & 3

    def distribution(self, j):
        out = [0.0] * 4
        flag = 1 << j
        for m, s, p in zip(self.mask, self.shift, self.w):
            out[s if m & flag else 0] += p
        return out

    def decide(self, x, t, left):
        if t > 1:
            h, r = self.hazards(t)
            a, b = self.w[:2]
            c = sum(self.w[2:])
            self.w = [.975*p + (.003*(a+b)+.005*c)*q
                      for p, q in zip(self.w, self.prior)]
            self.w[0] = (.997-h)*a + r*b + .014*c
            self.w[1] = h*a + (.997-r)*b + .006*c
        j = self.index(x)
        dist = self.distribution(j)
        move = max(range(4), key=dist.__getitem__)
        pred = (self.base(x) + move) & 3
        a, b = self.w[:2]
        region = (self.mask[1] >> j) & 1
        pos = self.n*b / (a+b or 1.)
        i = min(self.n-1, int(pos))
        tab = self.table[t,left]
        margin = (1+i-pos)*tab[i][region] + (pos-i)*tab[i+1][region]
        ask = margin > 0
        k = 33
        if a+b < .88:
            k, gain = self.alternative(t)
            if a+b < .6 or not ((self.mask[1] >> k) & 1):
                ask = gain > dist[move] + 1/92
        z = (k >> 4, (k >> 2) & 3, k & 3, k & 3)
        return pred, left > 0 and t < 96 and ask, z

    def alternative(self, t):
        # Fall back to pairwise value estimates for other fault types.
        best = sorted(range(len(self.w)), key=self.w.__getitem__, reverse=True)[:12]
        score = [0.0] * 64
        for r, i in enumerate(best):
            if self.w[i] <= 0:
                break
            for j in best[:r]:
                u, v = self.mask[i], self.mask[j]
                disagree = u ^ v if self.shift[i] == self.shift[j] else u | v
                fraction = disagree.bit_count() / 64
                survival = (1 - .025) * (1 - self.rate * fraction)
                days = (1 - .025) * (1 - survival ** max(1, 96 - t)) / (1 - survival)
                diff = self.w[i] * self.w[j] * fraction * days
                while disagree:
                    bit = disagree & -disagree
                    score[bit.bit_length() - 1] += diff
                    disagree ^= bit
        k = max(range(64), key=score.__getitem__)
        if score[k] == 0:
            k = 33
        gain = score[k] / max(0.5, max(self.distribution(k)))
        return k, gain

    def observe(self, x, z, value):
        if value is None:
            return False
        point = x if z is None else z
        flag = 1 << self.index(point)
        delta = (value - self.base(point)) & 3
        if delta:
            self.errors += 1
        wrong = 1 / 93 if z is None else 0.0
        update = [p if (s if m & flag else 0) == delta else p * wrong
                  for p, m, s in zip(self.w, self.mask, self.shift)]
        total = sum(update)
        if total:
            self.w = [p / total for p in update]
        if not self.alarm and ((z is not None and delta != 0) or
                               (self.errors >= 2 and self.w[0] < 0.05)):
            self.alarm = True
            return True
        return False
