"""双栏中缝签。"""
import random

ACTIONS = 2
HEIGHT = 29


class Game:
    def __init__(self, p):
        if len(p) != 10 or any(type(d) is not int or not 0 <= d <= 9 for d in p):
            raise ValueError("场景应包含十个十进制数字")
        self.case_id = "gutter-tabs-" + "".join(map(str, p))
        self.status = "playing"
        self.score = 0
        self.p = tuple(p)
        self.bottom = [0, 0]
        self.occupied = set()
        self.placements = []

    def image(self):
        data = bytearray()
        for d in self.p:
            height = 3 + d % 5
            data.extend((32 * height, 200, 0) if d < 5 else (32 * height, 0, 200))
        for column, y in self.placements:
            level = 8 * (y + 1)
            data.extend((level, 200, 0) if column == 0 else (level, 0, 200))
        data.extend(bytes(3 * (10 - len(self.placements))))
        return bytes(data)

    def step(self, action):
        if self.status != "playing" or type(action) is not int or action not in (0, 1):
            raise ValueError("不可执行该动作")
        d = self.p[len(self.placements)]
        height = 3 + d % 5
        offset = 0 if d < 5 else height - 2
        y = self.bottom[action]
        while y + offset in self.occupied or y + offset + 1 in self.occupied:
            y += 1
        self.placements.append((action, y))
        self.occupied.update((y + offset, y + offset + 1))
        self.bottom[action] = y + height
        if self.bottom[action] > HEIGHT:
            self.status = "lost"
        else:
            self.score += 1
            if self.score == 10:
                self.status = "won"


def make(seed, variant):
    rng = random.Random(seed)
    p = [rng.randrange(10) for _ in range(10)]
    if variant == "stress":
        p.sort(key=lambda d: d % 5)
    elif variant != "standard":
        raise ValueError("未知档位")
    return Game(p)
