import random

RECIPES = (
    (3, 0, 0), (0, 3, 0), (0, 0, 3),
    (2, 1, 0), (0, 2, 1), (1, 0, 2),
    (2, 0, 1), (1, 2, 0), (0, 1, 2),
    (1, 1, 1),
)
STATUS_CODE = {"playing": 0, "won": 128, "lost": 255}


class Game:
    def __init__(self, p):
        if (type(p) is not list or len(p) != 10
                or any(type(x) is not int or not 0 <= x <= 9 for x in p)):
            raise ValueError("场景须为十个 0 到 9 的整数构成的列表")
        self.case_id = "".join(map(str, p))
        self.orders = tuple(RECIPES[x] for x in p)
        self.stock = [2, 2, 2]
        self.last = -1
        self.turn = 0
        self.score = 0
        self.status = "playing"

    def image(self):
        cards = bytes(85 * x for order in self.orders for x in order)
        stock = bytes(40 * x for x in self.stock)
        info = bytes((20 * self.turn, 85 * (self.last + 1), STATUS_CODE[self.status]))
        return cards + stock + info

    def step(self, action):
        if self.status != "playing" or type(action) is not int or action not in range(3):
            raise ValueError("此时无法执行该动作")
        amount = 4 if self.last == action else 2
        self.stock[action] = min(6, self.stock[action] + amount)
        self.last = action
        self.turn += 1
        if self.turn <= 2:
            return
        order = self.orders[self.score]
        if any(self.stock[i] < order[i] for i in range(3)):
            self.status = "lost"
            return
        for i in range(3):
            self.stock[i] -= order[i]
        self.score += 1
        if self.score == len(self.orders):
            self.status = "won"


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("未知场景档位")
    rng = random.Random(seed)
    start = 0 if variant == "standard" else 3
    return Game([rng.randrange(start, 10) for _ in range(10)])
