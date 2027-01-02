import random

ACTIONS = 2
FUTURE, WAITING, SENT, LEFT = 40, 100, 180, 255


class Game:
    def __init__(self, p):
        if len(p) != 10 or any(type(d) is not int or not 0 <= d <= 9 for d in p):
            raise ValueError("预约表需要十个数字")
        self.case_id = "".join(map(str, p))
        self.status = "playing"
        self.score = 0
        self.turn = 1
        self.ready = True
        self.sizes = [(d + 2) // 3 for d in p]
        self.waits = [(d - 1) % 3 if d else 0 for d in p]
        self.state = [FUTURE if d else 0 for d in p]
        self._arrive()

    def _arrive(self):
        i = self.turn - 1
        if self.state[i] == FUTURE:
            self.state[i] = WAITING

    def image(self):
        pixels = bytearray()
        for n, w, state in zip(self.sizes, self.waits, self.state):
            pixels.extend((80 * n, 80 * (1 + w) if n else 0, state))
        pixels.extend((20 * self.turn, 255 if self.ready else 0, 8 * self.score))
        return bytes(pixels)

    def step(self, action):
        if self.status != "playing" or type(action) is not int or action not in (0, 1):
            raise ValueError("动作无效")
        depart = self.ready and action == 1 and WAITING in self.state
        if depart:
            seats = 5
            for i, state in enumerate(self.state):
                if state != WAITING:
                    continue
                if self.sizes[i] > seats:
                    break
                seats -= self.sizes[i]
                self.score += self.sizes[i]
                self.state[i] = SENT

        for i, state in enumerate(self.state):
            if state == WAITING and (self.turn == 10 or self.turn == i + 1 + self.waits[i]):
                self.state[i] = LEFT
        self.turn += 1
        if self.turn == 11:
            self.ready = False
            self.status = "won" if 5 * self.score >= 4 * sum(self.sizes) else "lost"
        else:
            self.ready = not depart
            self._arrive()


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("未知场景类型")
    r = random.Random(seed)
    if variant == "standard":
        return Game([r.randrange(10) for _ in range(10)])
    return Game([r.randrange(1, 10) for _ in range(10)])
