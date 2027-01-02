import random

ACTIONS = 3


class Game:
    def __init__(self, p, changed=False):
        if (type(p) is not list or len(p) != 8
                or any(type(v) is not int or not 0 <= v <= 9 for v in p)):
            raise ValueError("场景须为八位数字列表")
        self.case_id = "".join(str(v) for v in p)
        self.changed = changed
        self.dust = [30 + v for v in p[:3]]
        self.rate = [1 + 2*v for v in p[3:6]]
        self.cap = 68 + p[6]
        self.target = 50 + p[7]
        self.time = 0
        self.last = None
        self.status = "playing"
        self.score = 0

    def image(self):
        tag = {"playing": 0, "won": 1, "lost": 2}[self.status]
        head = 0 if self.last is None else self.last + 1
        return bytes((*self.dust, *self.rate, self.cap, self.target,
                      self.time, head, tag, self.score))

    def step(self, u):
        if self.status != "playing" or type(u) is not int or not 0 <= u < ACTIONS:
            raise ValueError("当前不能执行此动作")
        self.time += 1
        for i in range(3):
            self.dust[i] += self.rate[i]
        self.dust[u] -= 18
        if self.last is not None:
            release = (u == self.last) if self.changed else (u != self.last)
            if release:
                self.dust[self.last] -= 36
        self.dust = [max(0, v) for v in self.dust]
        self.last = u
        peak = max(self.dust)
        if peak > self.cap or (self.time == 7 and peak > self.target):
            self.status = "lost"
        elif self.time == 7:
            self.status = "won"
            self.score = 100
        else:
            self.score += 10


def make(seed, variant):
    r = random.Random(seed)
    p = [r.randrange(10) for _ in range(8)]
    if variant == "standard":
        return Game(p, False)
    if variant == "stress":
        return Game(p, True)
    raise ValueError("未知场景类型")
