from itertools import product

LEVELS = (0, 1, 2, 3)
SHARE = .003
FORWARD = .016
REVERSE = .003


def baseline(x):
    a, b, c, d = x
    return (a + (b & 2) + c) % 4


def revision(x):
    return 2 if x[0] >= 2 and x[2] % 2 else 0


def tables():
    rules = list(product(LEVELS, repeat=4))
    columns = tuple(zip(*rules))
    mass = [.5 / 256 + .5 * 3 ** r.count(0) / 6 ** 4 for r in rules]
    return columns, mass


def swaps(x):
    out = []
    for j, u in enumerate(x):
        for v in x[j + 1:]:
            for z in (v - u, u - v, 2 * (v - u), (v & 2) - (u & 2),
                      (v & 1) - (u & 1), (u & 1) - (v & 1)):
                out.extend((z % 4, (z + 1) % 4, (z + 2) % 4, (z + 3) % 4))
    return out


class Policy:
    def __init__(self):
        self.columns, mass = tables()
        # 前两项是台架支持的两种规律。其余保留第一版的一般修正。
        self.prior = [.36, .05, .12, .03, .03, .03]
        self.prior.extend(.055 * p for p in mass * 4)
        self.prior.extend([.16 / 144] * 144)
        self.w = [p * .02 for p in self.prior]
        self.w[0] += .98
        self.fast = self.slow = 1.
        self.balance = 0
        self.alarmed = False

    def act(self, x):
        self.base = baseline(x)
        self.pred = [0, revision(x), (x[3] - x[2]) % 4, 1, 2, 3]
        for v in x:
            self.pred.extend(self.columns[v])
        self.pred.extend(swaps(x))
        # 只在两条规律给出不同预测时，为切换规律预留权重。
        if self.pred[1]:
            shift = self.w[0] * FORWARD - self.w[1] * REVERSE
            self.w[0] -= shift
            self.w[1] += shift
        scores = [0., 0., 0., 0.]
        for r, p in zip(self.pred, self.w):
            scores[r] += p
        return (self.base + max(LEVELS, key=scores.__getitem__)) % 4

    def observe(self, x, y):
        r = (y - self.base) % 4
        post = [p if z == r else p / 93 for z, p in zip(self.pred, self.w)]
        scale = (1 - SHARE) / sum(post)
        self.w = [scale * w + SHARE * p for w, p in zip(post, self.prior)]
        if self.alarmed:
            return False
        # 相对初始规律的似然比为 93 的 balance 次方，允许随时重新起算。
        if self.pred[1]:
            if r == 2:
                self.balance += 1
            elif r == 0:
                self.balance = 0
        # 保留对其他变化的检测，收紧通用报警阈值。
        self.fast = max(1., self.fast * (24 if r else 8 / 31))
        self.slow = max(1., self.slow * (8 if r else 24 / 31))
        if self.balance >= 2 or max(self.fast, self.slow) >= 100000:
            self.alarmed = True
            return True
        return False
