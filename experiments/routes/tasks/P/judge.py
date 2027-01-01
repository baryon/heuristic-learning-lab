import random


class Game:
    def __init__(self, bands, targets):
        self._bands = bands
        self._targets = targets
        self._left = 14
        self._case_id = "loop-print-" + "".join(
            str(x) for row in bands + targets for x in sorted(row)
        )

    @property
    def case_id(self):
        return self._case_id

    @property
    def score(self):
        hits = sum(len(row & goal) for row, goal in zip(self._bands, self._targets))
        return 100 * hits // 12

    @property
    def status(self):
        if self._left:
            return "playing"
        return "won" if self.score >= 91 else "lost"

    def image(self):
        rgb = bytearray()
        for row, goal in zip(self._bands, self._targets):
            for cells, color in ((row, b"\xff\xb4\x3c"), (goal, b"\x46\xd6\xd0")):
                for x in range(10):
                    rgb.extend(color if x in cells else b"\x20\x2c\x40")
        for y in range(2):
            for x in range(7):
                rgb.extend(b"\xf0\xf4\xff" if 7*y+x < self._left else b"\x50\x5c\x70")
            rgb.extend(bytes(9))
        return bytes(rgb)

    def step(self, action):
        if not self._left or type(action) is not int or not 0 <= action <= 4:
            raise ValueError("动作无效或已终局")
        if action != 4:
            moving = [action]
            if 9 in self._bands[action]:
                moving.append((action + 1) % 4)
            for i in moving:
                self._bands[i] = frozenset((x + 1) % 10 for x in self._bands[i])
        self._left -= 1


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("未知档位")
    rng = random.Random(seed)
    bands, targets = [], []
    for _ in range(4):
        row = frozenset(rng.sample(range(10), 3))
        shift = rng.randrange(0 if variant == "standard" else 2, 10)
        bands.append(row)
        targets.append(frozenset((x + shift) % 10 for x in row))
    return Game(bands, targets)
