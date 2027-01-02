import random


PAIRS = ((0, 0), (0, 1), (0, 2), (0, 3), (1, 1),
         (1, 2), (1, 3), (2, 2), (2, 3), (3, 3))
COLORS = (bytes((255, 0, 0)), bytes((0, 255, 0)),
          bytes((0, 0, 255)), bytes((255, 255, 0)))
STATUS = {"playing": 0, "won": 128, "lost": 255}


class Game:
    def __init__(self, p):
        if (not isinstance(p, list) or len(p) != 10
                or any(type(v) is not int or not 0 <= v <= 9 for v in p)):
            raise ValueError("场景须为十个 0 到 9 的整数")
        self.case_id = "shuttle-sort-" + "".join(map(str, p))
        self.slots = [p[j:j + 2] for j in range(0, 10, 2)]
        self.position = 0
        self.remaining = 16
        self.score = 0
        self.status = "playing"

    def image(self):
        pixels = bytearray(75)
        for col, slot in enumerate(self.slots):
            for k, item in enumerate(slot):
                for j, port in enumerate(PAIRS[item]):
                    start = 3 * (5 * (2 * k + j) + col)
                    pixels[start:start + 3] = COLORS[port]
        start = 3 * (20 + self.position)
        pixels[start:start + 3] = COLORS[self.position]
        pixels[72:] = bytes((15 * self.remaining, STATUS[self.status], 15 * self.score))
        return bytes(pixels)

    def step(self, action):
        if self.status != "playing" or type(action) is not int or not 0 <= action <= 6:
            raise ValueError("仅可在进行中提交 0 到 6 的整数")
        if action == 0:
            self.position = max(0, self.position - 1)
        elif action == 1:
            self.position = min(3, self.position + 1)
        else:
            slot = self.slots[action - 2]
            if slot and self.position in PAIRS[slot[0]]:
                slot.pop(0)
                self.score += 1
        self.remaining -= 1
        if self.score == 10:
            self.status = "won"
            self.score += self.remaining
        elif self.remaining == 0:
            self.status = "lost"


def make(seed, variant):
    r = random.Random(seed)
    if variant == "standard":
        p = [r.randrange(10) for _ in range(10)]
    elif variant == "stress":
        p = [r.choice((0, 4, 7, 9)) if r.randrange(4)
             else r.choice((1, 2, 3, 5, 6, 8)) for _ in range(10)]
    else:
        raise ValueError("未知场景档位")
    return Game(p)
