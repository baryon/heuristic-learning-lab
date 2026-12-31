"""Signal survey. Coordinates in actions are zero-based, and the opening is free."""
import random
from collections import deque


class Game:
    SIZE = 8
    TOTAL = 8

    def __init__(self, seed: int, limit: int):
        if type(limit) is not int or limit < 0:
            raise ValueError("limit must be a nonnegative integer")
        self.limit = limit
        self.steps = self.score = 0
        self.status = "playing"
        self._grid = [[-1] * self.SIZE for _ in range(self.SIZE)]
        start = (3, 3)
        quiet = {start, *self._adjacent(*start)}
        pool = [(r, c) for r in range(self.SIZE) for c in range(self.SIZE)
                if (r, c) not in quiet]
        self._hazards = set(random.Random(seed).sample(pool, self.TOTAL))
        self._expose(start)
        self._check_end()

    @property
    def done(self):
        return self.status != "playing"

    @classmethod
    def _adjacent(cls, r, c):
        for y in range(max(0, r - 1), min(cls.SIZE, r + 2)):
            for x in range(max(0, c - 1), min(cls.SIZE, c + 2)):
                if (y, x) != (r, c):
                    yield y, x

    def _expose(self, cell):
        pending = deque([cell])
        while pending:
            r, c = pending.popleft()
            if self._grid[r][c] != -1:
                continue
            nearby = tuple(self._adjacent(r, c))
            signal = sum(n in self._hazards for n in nearby)
            self._grid[r][c] = signal
            self.score += 1
            if signal == 0:
                pending.extend(nearby)

    def _check_end(self):
        if self.score == self.SIZE ** 2 - self.TOTAL:
            self.status = "won"
        elif self.steps >= self.limit:
            self.status = "limit"

    def observe(self) -> dict:
        return {"grid": [row[:] for row in self._grid], "total": self.TOTAL}

    def step(self, action: dict) -> None:
        if self.done:
            raise ValueError("episode has ended")
        if type(action) is not dict or set(action) != {"r", "c"}:
            raise ValueError("expected exactly r and c")
        r, c = action["r"], action["c"]
        if not all(type(v) is int and 0 <= v < self.SIZE for v in (r, c)):
            raise ValueError("coordinate out of range")
        if self._grid[r][c] != -1:
            raise ValueError("cell already exposed")
        self.steps += 1
        if (r, c) in self._hazards:
            self.status = "lost"
            return
        self._expose((r, c))
        self._check_end()
