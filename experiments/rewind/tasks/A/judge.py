import random

ACTIONS = 3
LIMIT = 10
BUDGET = 32
SIZES = (4, 3, 3)


class Game:
    def __init__(self, p):
        if (type(p) is not list or len(p) != 10
                or any(type(v) is not int or not 0 <= v <= 9 for v in p)):
            raise ValueError("需要十个 0 至 9 的整数")
        self.case_id = "".join(map(str, p))
        self.tapes = (p[:4], p[4:7], p[7:])
        self.head = 0
        self.last = -1
        self.turn = 0
        self.count = 0
        self.energy = 0
        self.status = "playing"
        self.score = 0

    def image(self):
        data = bytearray(36)
        for lane, tape in enumerate(self.tapes):
            first = SIZES[lane] - len(tape)
            for col, die in enumerate(tape, first):
                offset = 12 * lane + 3 * col
                data[offset:offset+3] = bytes((25 * die, 160, 255))
        data[21:24] = bytes((25 * self.head, 80 * (self.last + 1), 25 * self.turn))
        code = {"playing": 80, "won": 255, "lost": 0}[self.status]
        data[33:36] = bytes((2 * self.energy, 25 * self.count, code))
        return bytes(data)

    def step(self, action):
        if (self.status != "playing" or type(action) is not int
                or not 0 <= action < ACTIONS):
            raise ValueError("无法执行动作")
        self.turn += 1
        tape = self.tapes[action]
        if tape:
            die = tape.pop(0)
            self.energy += abs(self.head - die)
            if self.last != -1 and self.last != action:
                self.energy += 1
            self.head = die
            self.last = action
            self.count += 1
        self.score = self.count
        if self.turn == LIMIT:
            self.energy += 9 - self.head
            self.head = 9
            if self.count == LIMIT and self.energy <= BUDGET:
                self.status = "won"
                self.score += 1 + BUDGET - self.energy
            else:
                self.status = "lost"


def make(seed, variant):
    r = random.Random(seed)
    if variant == "standard":
        return Game([r.randrange(10) for _ in range(10)])
    if variant == "stress":
        return Game(r.sample(range(10), 10))
    raise ValueError("未知档位")
