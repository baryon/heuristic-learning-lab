"""Drift: fill cargo decks. A cleared deck earns extra for its central hatch."""
import random

_SHAPES = (
    ((0, 0), (1, 0)),
    ((0, 0), (1, 0), (2, 0)),
    ((0, 0), (0, 1), (1, 1)),
    ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2)),
    ((0, 0), (1, 0), (0, 1), (1, 1), (1, 2)),
    ((0, 0), (2, 0), (0, 1), (1, 1), (2, 1)),
    ((0, 0), (0, 1), (0, 2), (1, 2), (2, 2)),
)


def _turn(shape):
    return tuple((max(p[1] for p in shape) - y, x) for x, y in shape)


class Game:
    def __init__(self, seed: int, limit: int):
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")
        self._rng = random.Random(seed)
        self._limit = limit
        self._grid = [[0] * 9 for _ in range(13)]
        self._turns = self.cleared = self.score = 0
        self.done, self.status = False, "playing"
        self._draw()

    def _draw(self):
        self._color = self._rng.randrange(1, len(_SHAPES) + 1)
        self._shape = _SHAPES[self._color - 1]
        if any(any(row) for row in self._grid[:3]):
            shape = self._shape
            for _ in range(4):
                for x in range(9 - max(i for i, j in shape)):
                    if all(not self._grid[r][x + i] for i, j in shape for r in range(j + 1)):
                        return
                shape = _turn(shape)
            self.done, self.status = True, "lost"

    def observe(self):
        return dict(grid=[row[:] for row in self._grid],
                    piece=[list(p) for p in self._shape] if not self.done else [],
                    color=self._color, cleared=self.cleared, score=self.score,
                    turn=self._turns, limit=self._limit, hatch=4)

    def step(self, action: dict) -> None:
        if self.done:
            raise ValueError("game over")
        x, rotation, cells = action.get("x"), action.get("rotation"), action.get("cells")
        if type(x) is not int or type(rotation) is not int or rotation not in range(4):
            raise ValueError("invalid column or rotation")
        shape = self._shape
        for _ in range(rotation):
            shape = _turn(shape)
        if x < 0 or any(x + i >= 9 for i, j in shape):
            raise ValueError("out of bounds")
        if any(self._grid[r][x + i] for i, j in shape for r in range(j + 1)):
            raise ValueError("blocked entry")
        row = -1
        while all(row + 1 + j < 13 and not self._grid[row + 1 + j][x + i]
                  for i, j in shape):
            row += 1
        landing = sorted([x + i, row + j] for i, j in shape)
        if (not isinstance(cells, list)
                or any(not isinstance(p, list) or len(p) != 2
                       or any(type(v) is not int for v in p) for p in cells)
                or sorted(cells) != landing):
            raise ValueError("predicted cells do not match gravity")
        for i, j in landing:
            self._grid[j][i] = self._color
        filled = [y for y, line in enumerate(self._grid) if all(line)]
        hatches = sum(i == 4 and j in filled for i, j in landing)
        self.score += len(landing) + 18 * len(filled) + 9 * hatches
        self.cleared += len(filled)
        if filled:
            self._grid = [[0] * 9 for _ in filled] + [
                line for y, line in enumerate(self._grid) if y not in filled]
        self._turns += 1
        if self._turns >= self._limit:
            self.done, self.status = True, "won"
        else:
            self._draw()
