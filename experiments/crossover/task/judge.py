"""双馆巡签。"""
from random import Random


_MOVES = ((0, -1), (1, 0), (0, 1), (-1, 0))
_COLORS = {
    ".": bytes((34, 46, 66)),
    "#": bytes((116, 127, 145)),
    "*": bytes((255, 193, 56)),
    "@": bytes((79, 228, 217)),
    "|": bytes((9, 15, 26)),
    "+": bytes((124, 216, 95)),
    "-": bytes((61, 61, 69)),
}


def _move(index, direction, walls):
    dx, dy = _MOVES[direction]
    x, y = index % 5 + dx, index // 5 + dy
    target = y * 5 + x
    if 0 <= x < 5 and 0 <= y < 5 and target not in walls:
        return target
    return index


def _hall(rng, count):
    cells = [p for p in range(25) if p != 12]
    while True:
        walls = set(rng.sample(cells, count))
        reachable = {12}
        stack = [12]
        while stack:
            p = stack.pop()
            for d in range(4):
                q = _move(p, d, walls)
                if q not in reachable:
                    reachable.add(q)
                    stack.append(q)
        if len(reachable) == 25 - count:
            break
    stamps = set(rng.sample([p for p in cells if p not in walls], 6))
    return walls, stamps


class _Game:
    def __init__(self, rng, count):
        self._halls = [_hall(rng, count) for _ in range(2)]
        self._positions = [12, 12]
        self._left = 16
        self._case_id = "twin-halls/" + "/".join(self._layout(i) for i in range(2))
        self.status = "playing"
        self.score = 0

    @property
    def case_id(self):
        return self._case_id

    def _layout(self, i):
        walls, stamps = self._halls[i]
        return "".join("@" if p == self._positions[i] else "#" if p in walls
                       else "*" if p in stamps else "." for p in range(25))

    def image(self):
        left, right = self._layout(0), self._layout(1)
        timer = "+" * self._left + "-" * (16 - self._left)
        left += "|" + timer[:4] + "|" + timer[8:12]
        right += timer[4:8] + "|" + timer[12:] + "|"
        return b"".join(_COLORS[c] for y in range(0, 35, 5)
                        for c in left[y:y + 5] + "|" + right[y:y + 5])

    def step(self, action):
        if self.status != "playing" or type(action) is not int or not 0 <= action < 4:
            raise ValueError("无效指令或本局已结束")
        for i, (walls, stamps) in enumerate(self._halls):
            p = _move(self._positions[i], action, walls)
            self._positions[i] = p
            stamps.discard(p)
        self._left -= 1
        done = 12 - sum(len(stamps) for _, stamps in self._halls)
        self.score = done * 100 // 12
        if self._left == 0 or done == 12:
            self.status = "won" if done >= 11 else "lost"


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("未知模式")
    return _Game(Random(seed), 3 if variant == "standard" else 6)
