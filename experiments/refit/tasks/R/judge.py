import random


ACTIONS = 3


class Game:
    def __init__(self, p, changed=False):
        if (type(p) is not list or len(p) != 8
                or any(type(d) is not int or not 0 <= d <= 9 for d in p)):
            raise ValueError("赛道由八个十进制数字组成")
        self.case_id = "".join(str(d) for d in p)
        self.status = "playing"
        self.score = 0
        self._changed = changed
        self._t = 0
        self._y = 0
        self._v = 0
        self._q = 0
        self._gates = tuple(
            (d % 5 - 2, 1 if d >= 5 else -1, 1 if i == 7 else 2)
            for i, d in enumerate(p)
        )
        self._chart = bytes(
            b for center, field, radius in self._gates
            for b in (128 + center, 128 + field, radius)
        )

    def image(self):
        code = {"playing": 0, "won": 1, "lost": 2}[self.status]
        return self._chart + bytes((
            self._t, 128 + self._y, 128 + self._v,
            128 + self._q, self.score, code
        ))

    def step(self, u):
        if self.status != "playing" or type(u) is not int or not 0 <= u < ACTIONS:
            raise ValueError("当前不能执行该动作")

        center, field, radius = self._gates[self._t]
        thrust = u - 1
        self._v = max(-2, min(2, self._v + thrust + self._q))
        self._y += self._v
        self._t += 1

        if thrust == field:
            self._q = 0
        elif self._changed and thrust == 0:
            self._q = -field
        else:
            self._q = field

        offset = abs(self._y - center)
        if offset > radius or (self._t == 8 and self._v * field < 0):
            self.status = "lost"
            return
        self.score += 30 - offset - 3 * abs(thrust)
        if self._t == 8:
            self.score += 15
            self.status = "won"


def make(seed, variant):
    r = random.Random(seed)
    p = [r.randrange(10) for _ in range(8)]
    if variant == "standard":
        return Game(p, False)
    if variant == "stress":
        return Game(p, True)
    raise ValueError("未知赛制")
