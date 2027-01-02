import random


ACTIONS = 3
SUN = (0, 0, 1, 2, 2, 1, 0, 1, 2, 1)


class Game:
    def __init__(self, p):
        if len(p) != 10 or any(type(x) is not int or not 0 <= x <= 9 for x in p):
            raise ValueError("场景应当包含十个十进制数字")
        self.case_id = "".join(map(str, p))
        self.water = list(p[:3])
        self.flow = tuple(x + 1 for x in p[3:9]) + (4,)
        self.phase = p[9]
        self.day = 0
        self.status = "playing"
        self.score = 0

    def _demand(self):
        if self.status != "playing":
            return (0, 0, 0)
        return tuple(4 if i == SUN[(self.phase + self.day) % 10] else 1 for i in range(3))

    def image(self):
        frame = bytearray()
        for w in self.water:
            frame.extend((0, 0, 25 * w))
        marker = {"playing": 255, "won": 128, "lost": 0}[self.status]
        frame.extend((30 * self.day, marker, 25 * self.phase))
        for d in self._demand():
            frame.extend((60 * d, 0, 0))
        for q in self.flow:
            frame.extend((0, 20 * q, 25 * q))
        return bytes(frame)

    def step(self, action):
        if self.status != "playing" or type(action) is not int or not 0 <= action < ACTIONS:
            raise ValueError("动作无效或本局已结束")
        self.water[action] = min(10, self.water[action] + self.flow[self.day])
        balances = [w - d for w, d in zip(self.water, self._demand())]
        self.water = [max(0, b) for b in balances]
        self.day += 1
        if min(balances) < 0:
            self.status = "lost"
        else:
            self.score += 1
            if self.day == 7:
                self.status = "won"


def make(seed, variant):
    rng = random.Random(seed)
    if variant == "standard":
        return Game([rng.randrange(10) for _ in range(10)])
    if variant == "stress":
        p = [rng.randrange(10) for _ in range(3)]
        first = rng.randrange(2)
        for t in range(6):
            p.append(6 * ((t + first) % 2) + rng.randrange(4))
        p.append(rng.randrange(10))
        return Game(p)
    raise ValueError("场景档位无效")
