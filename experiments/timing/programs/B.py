class Policy:
    def __init__(self, dense):
        self.feedback = 1.0 if dense else 0.125
        self.alarmed = False
        self.base = 1.0
        # Each mask has three states with additive offsets 1, 2 and 3.
        self.cells = []
        self.hit = [[] for _ in range(64)]
        self.weights = []
        prior = []

        def add(indices, mass, mid=0.5):
            side = mass * (1 - mid) / 2
            prior.append((side, mass * mid, side))
            for j in indices:
                self.hit[j].append(len(self.cells))
            self.cells.append(indices)
            self.weights.append([0., 0., 0.])

        domain = range(64)
        # Bits of the cell index run from c0 to c1,b0,b1,a0,a1.
        self.known = [j for j in domain if (j & 33) == 33]
        # Stratify by a>=2, b>=2 and c odd before trying candidate tests.
        self.groups = [[j for j in domain if j & 41 == group]
                       for group in (33, 41, 1, 9, 32, 40, 0, 8)]
        add(self.known, 0.62, 0.90)
        add(list(domain), 0.025)
        for i in range(6):
            for bit in (0, 1):
                add([j for j in domain if j >> i & 1 == bit], 0.006)
            for k in range(i):
                for bit in (0, 1):
                    add([j for j in domain if (j >> i ^ j >> k) & 1 == bit],
                        0.0015)
                mask = (1 << i) | (1 << k)
                for pattern in (0, 1 << i, 1 << k, mask):
                    if mask == pattern == 33:
                        continue
                    overlap = (pattern & 33) != 0
                    add([j for j in domain if j & mask == pattern],
                        0.006 if overlap else 0.003)
        total = sum(map(sum, prior))
        self.prior = [(a / total, b / total, c / total) for a,b,c in prior]

    def _advance(self):
        # Chance to enter a fault, recover, or draw a new fault.
        fault = 1 - self.base
        entry = 0.015 * self.base + 0.003 * fault
        self.base = 0.985 * self.base + 0.006 * fault
        for w, (a, b, c) in zip(self.weights, self.prior):
            w[0] = 0.991 * w[0] + entry * a
            w[1] = 0.991 * w[1] + entry * b
            w[2] = 0.991 * w[2] + entry * c

    def _marginals(self, masks):
        # Joint mass of each nonzero offset at every cell and membership
        # in one of the selected masks (all masks for ordinary prediction).
        p = [[0., 0., 0.] for _ in range(64)]
        for i in masks:
            a,b,c = self.weights[i]
            for j in self.cells[i]:
                row = p[j]
                row[0] += a
                row[1] += b
                row[2] += c
        return p

    def _gain(self, z, p, top):
        # Expected increase in correct predictions, averaged over next x.
        # If z has nonzero offset k, any other cell has offset k or 0.
        u,v,w = p[z]
        other = 1 - u - v - w
        joint = self._marginals(self.hit[z])
        score = 0.
        for (a,b,c), (r,s,t) in zip(p, joint):
            score += max(r, u-r) + max(s, v-s) + max(t, w-t)
            a,b,c = a-r, b-s, c-t
            score += max(a, b, c, other-a-b-c)
        return max(0., (score - top) / 64)

    def decide(self, x, t, left):
        if t > 1:
            self._advance()
        a,b,c,d = x
        j = 16*a+4*b+c
        p = self._marginals(range(len(self.weights)))
        prob = [1-sum(p[j])] + p[j]
        best = max(prob)
        pred = (a+c+2*(b>=2)+prob.index(best)) % 4

        # Shortlist one high-disagreement point per stratum.
        total = 0.
        gini = []
        for r,s,u in p:
            q = 1-r-s-u
            total += max(q,r,s,u)
            gini.append(1-q*q-r*r-s*s-u*u)
        choices = [max(group, key=gini.__getitem__) for group in self.groups]
        merit = -1.
        for k in choices:
            gain = self._gain(k, p, total)
            value = gain + 0.015*gini[k]
            if value > merit:
                merit, z, benefit = value, k, gain
        cc = z % 4
        probe = (z >> 4, z >> 2 & 3, cc, cc)

        # Approximate the number of future items before passive evidence
        # or a switch erases the advantage. Discount current passive data too.
        ambiguity = 1 - max(1-sum(p[z]), *p[z])
        spread = min(1., max(0.10, benefit / max(ambiguity, 1e-9)))
        rate = 0.014 + 0.9 * self.feedback * spread
        horizon = (1 - (1-rate)**(96-t)) / rate
        # A clean accuracy p scores (1+92*p)/96. Convert the forfeited
        # score to the same units as the improvement in clean accuracy.
        cost = best + 1/92
        if left and benefit * horizon > cost:
            passive = self._gain(j, p, total)
            net = (benefit - 0.90*self.feedback*passive) * horizon
            ask = net > cost
        else:
            ask = False
        return pred, ask, probe

    def observe(self, x, z, value):
        if value is None:
            return False
        a,b,c,d = x if z is None else z
        j = 16*a+4*b+c
        delta = (value-a-c-2*(b>=2)) % 4
        # Ordinary wrong/correct likelihood ratio is (1/96)/(31/32).
        low = 1/93 if z is None else 0.
        outside = low if delta else 1.
        self.base *= outside
        total = self.base
        for row, cells in zip(self.weights, self.cells):
            if j in cells:
                row[0] *= 1. if delta == 1 else low
                row[1] *= 1. if delta == 2 else low
                row[2] *= 1. if delta == 3 else low
            else:
                row[0] *= outside
                row[1] *= outside
                row[2] *= outside
            total += sum(row)
        # Even an unexpected clean discrepancy on the first item can
        # be represented by conditioning a fresh fault prior.
        if not total:
            self.base = 1.
            self._advance()
            return self.observe(x, z, value)
        self.base /= total
        inv = 1/total
        for row in self.weights:
            row[0] *= inv
            row[1] *= inv
            row[2] *= inv
        if not self.alarmed and delta and (z is not None or self.base < 0.05):
            self.alarmed = True
            return True
        return False
