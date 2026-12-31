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
        self.prior = [0.45, 0.40]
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
        scale = 0.15 / sum(self.prior[2:])
        self.prior[2:] = [w * scale for w in self.prior[2:]]
        self.w = [1.0] + [0.0] * (len(self.mask) - 1)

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
            self.w = [(1 - self.h) * p + self.h * q
                      for p, q in zip(self.w, self.prior)]
        self.h = 0.010 if t < 12 else 0.031
        dist = self.distribution(self.index(x))
        move = max(range(4), key=dist.__getitem__)
        pred = (self.base(x) + move) & 3
        # Score each query by pairs of plausible rules it separates.
        # Savings expire on a regime refresh or informative feedback.
        best = sorted(range(len(self.w)), key=self.w.__getitem__, reverse=True)[:12]
        score = [0.0] * 64
        for r, i in enumerate(best):
            if self.w[i] <= 0:
                break
            for j in best[:r]:
                u, v = self.mask[i], self.mask[j]
                disagree = u ^ v if self.shift[i] == self.shift[j] else u | v
                fraction = disagree.bit_count() / 64
                survival = (1 - self.h) * (1 - self.rate * fraction)
                days = (1 - self.h) * (1 - survival ** max(1, 96 - t)) / (1 - survival)
                diff = self.w[i] * self.w[j] * fraction * days
                while disagree:
                    bit = disagree & -disagree
                    score[bit.bit_length() - 1] += diff
                    disagree ^= bit
        k = max(range(64), key=score.__getitem__)
        if score[k] == 0:
            k = 33
        z = (k >> 4, (k >> 2) & 3, k & 3, k & 3)
        gain = score[k] / max(0.5, max(self.distribution(k)))
        # The common 1/96 noise floor remains even on a wrong prediction.
        cost = dist[move] + 1 / 92
        return pred, left > 0 and t < 96 and gain > cost, z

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
