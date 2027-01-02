import random

ACTIONS = 3
_SIGN = (0, 1, -1)
_DRIFT = (-2, -2, -1, -1, -1, 1, 1, 1, 2, 2)


class Game:
    def __init__(self, p, changed=False):
        if (type(p) is not list or len(p) != 8
                or any(type(x) is not int or not 0 <= x <= 9 for x in p)):
            raise ValueError("场景必须为八个十进制数字组成的列表")
        self.p = tuple(p)
        self.case_id = "".join(map(str, p))
        self._echo = -2 if changed else 1
        self.t = 0
        self.b = p[0]
        self.a = 0
        self.score = 0
        self.status = "playing"

    def image(self):
        return bytes((self.t, self.b, self.a, *self.p, self.score))

    def step(self, u):
        if self.status != "playing" or type(u) is not int or not 0 <= u < ACTIONS:
            raise ValueError("此时无法执行该动作")
        x = self.p[self.t + 1]
        if u == 0:
            distance = min(self.b, 10 - self.b)
            self.score += (5 + x) * max(0, 2 - distance)
        self.b = (self.b + _DRIFT[x] + 3 * _SIGN[u] + self._echo * _SIGN[self.a]) % 10
        self.a = u
        self.t += 1
        if self.t == 7:
            weight = sum(5 + line for line in self.p[1:])
            self.status = "won" if 5 * self.score >= 4 * weight else "lost"


def make(seed, variant):
    r = random.Random(seed)
    p = [r.randrange(10) for _ in range(8)]
    if variant == "standard":
        return Game(p, False)
    if variant == "stress":
        return Game(p, True)
    raise ValueError("未知场景类别")
