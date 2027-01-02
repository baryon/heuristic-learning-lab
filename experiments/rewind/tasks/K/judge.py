import random

ACTIONS = 3


class Game:
    def __init__(self, p):
        if len(p) != 10 or any(type(d) is not int or not 0 <= d <= 9 for d in p):
            raise ValueError("需要十个十进制数字")
        self.case_id = "shadow-stands-" + "".join(map(str, p))
        self.cues = [(d % 5, 1 if d < 5 else 3) for d in p]
        self.stands = [0, 1]
        self.marks = []
        self.cost = 0
        self.score = 0
        self.status = "playing"

    def image(self):
        data = bytearray()
        t = len(self.marks)
        for i, (prop, fee) in enumerate(self.cues):
            blue = self.marks[i] if i < t else (255 if i == t else 0)
            data.extend((40 * (prop + 1), 70 * fee, blue))
        for prop in self.stands:
            data.extend((40 * (prop + 1), 0, 0))
        return bytes(data)

    def step(self, action):
        if type(action) is not int or not 0 <= action < ACTIONS:
            raise ValueError("动作只能是整数 0、1、2")
        if self.status != "playing":
            raise ValueError("演出已结束")

        prop, fee = self.cues[len(self.marks)]
        if prop in self.stands:
            self.score += fee
            self.marks.append(80)
        else:
            self.cost += fee
            if action < 2:
                self.stands[action] = prop
            self.marks.append(160)
        if len(self.marks) == 10:
            self.status = "won" if self.cost <= 9 else "lost"


def make(seed, variant):
    rng = random.Random(seed)
    if variant == "standard":
        return Game([rng.randrange(10) for _ in range(10)])
    if variant == "stress":
        p = [rng.randrange(10)]
        for _ in range(9):
            choices = [d for d in range(10) if d % 5 != p[-1] % 5]
            p.append(rng.choice(choices))
        return Game(p)
    raise ValueError("未知生成档位")
