import random

ACTIONS = 3
ORDERS = ("0", "1", "2", "01", "02", "10", "12", "20", "21", "*")
PARENTS = ((), (), (), (), (0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (7, 8))
PIXELS = (0, 1, 2, 3, 4, 5, 6, 8, 9, 12)


class Game:
    def __init__(self, p):
        if len(p) != 10 or any(type(d) is not int or not 0 <= d < 10 for d in p):
            raise ValueError("需要十个工单数字")
        self.orders = tuple(p)
        self.case_id = "".join(map(str, p))
        self.remaining = 10
        self.progress = [0] * 10  # 0 未开始，1 已完成首道待续，2 已交付
        self.status = "playing"
        self.score = 0

    def image(self):
        data = bytearray(48)
        for i, pos in enumerate(PIXELS):
            k = 3 * pos
            data[k] = 20 * (self.orders[i] + 1)
            data[k + 1] = 100 * self.progress[i]
            data[k + 2] = 20 * self.remaining
        return bytes(data)

    def step(self, action):
        if type(action) is not int or action not in range(ACTIONS):
            raise ValueError("非法模式")
        if self.status != "playing":
            raise ValueError("本局已结束")
        before = self.progress.copy()
        for i, digit in enumerate(self.orders):
            if before[i] == 2 or any(before[j] != 2 for j in PARENTS[i]):
                continue
            order = ORDERS[digit]
            if order[before[i]] in ("*", str(action)):
                self.progress[i] = 2 if before[i] + 1 == len(order) else 1
        self.remaining -= 1
        self.score = self.progress.count(2)
        if self.score == 10:
            self.status = "won"
        elif self.remaining == 0:
            self.status = "lost"


def make(seed, variant):
    rng = random.Random(seed)
    if variant == "standard":
        return Game([rng.randrange(10) for _ in range(10)])
    if variant == "stress":
        pool = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 3, 4, 5, 6, 7, 8)
        return Game([rng.choice(pool) for _ in range(10)])
    raise ValueError("未知档位")
