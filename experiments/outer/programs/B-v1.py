from itertools import product

# 对初始规律的出口作模四修正。每个成员代表一种固定的设置。
LEVELS = (0, 1, 2, 3)
SHARE = 0.012


def baseline(x):
    a, b, c, d = x
    return (a + (b & 2) + c) % 4


def tables():
    rules = list(product(LEVELS, repeat=4))
    columns = tuple(zip(*rules))
    # 一半质量均分给所有表，另一半偏向只改变少数取值的表。
    mass = [.5 / 256 + .5 * 3 ** r.count(0) / 6 ** 4 for r in rules]
    return columns, mass


def swaps(x):
    # 尝试把某一读数的贡献移到另一读数，或把两者对调。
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
        self.prior = [.41, .12, .03, .03, .03]
        self.prior.extend(.055 * p for p in mass * 4)
        self.prior.extend([.16 / 144] * 144)
        self.w = [p * .05 for p in self.prior]
        self.w[0] += .95
        self.fast = self.slow = 1.
        self.alarmed = False

    def act(self, x):
        self.base = baseline(x)
        self.pred = [0, (x[3] - x[2]) % 4, 1, 2, 3]
        for v in x:
            self.pred.extend(self.columns[v])
        self.pred.extend(swaps(x))
        scores = [0., 0., 0., 0.]
        for r, p in zip(self.pred, self.w):
            scores[r] += p
        return (self.base + max(LEVELS, key=scores.__getitem__)) % 4

    def observe(self, x, y):
        r = (y - self.base) % 4
        # 后验更新，预留小部分权重以便在下一轮切换设置。
        post = [p if z == r else p / 93 for z, p in zip(self.pred, self.w)]
        scale = (1 - SHARE) / sum(post)
        self.w = [scale * w + SHARE * p for w, p in zip(post, self.prior)]
        # 两个累积似然比都以初始规律为参照，行动适应后仍继续检测。
        self.fast = max(1., self.fast * (24 if r else 8 / 31))
        self.slow = max(1., self.slow * (8 if r else 24 / 31))
        if not self.alarmed and max(self.fast, self.slow) >= 10000:
            self.alarmed = True
            return True
        return False
