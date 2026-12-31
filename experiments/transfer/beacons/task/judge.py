"""Patrol all lights. Only the judge sees the seed and generates certified boards."""
import hashlib
import random
from collections import deque

STEPS = {"U": -10, "D": 10, "L": -1, "R": 1}
COLORS = [bytes.fromhex(c) for c in ("192b40", "8da2ba", "ffc857", "50e4c4")]
EDGE = bytes.fromhex("101d29")


def neighbors(cell):
    for key, delta in STEPS.items():
        other = cell + delta
        if 0 <= other < 100 and abs(other % 10 - cell % 10) <= 1:
            yield key, other


ADJ = [dict(neighbors(i)) for i in range(100)]


def solvable(start, walls, lights):
    """Judge-side reachability over (cell, remaining lights), independent of the policy."""
    masks = {cell: 1 << n for n, cell in enumerate(sorted(lights))}
    initial = (1 << len(lights)) - 1
    pending = deque([(start, initial, 0)])
    seen = {(start, initial)}
    while pending:
        cell, mask, steps = pending.popleft()
        if steps == 30:
            continue
        for other in ADJ[cell].values():
            if other in walls:
                continue
            rest = mask & ~masks.get(other, 0)
            if not rest:
                return True
            if (other, rest) not in seen:
                seen.add((other, rest))
                pending.append((other, rest, steps + 1))
    return False


class Game:
    status = "playing"
    score = steps = 0

    def __init__(self, start, walls, lights):
        self.player, self.walls, self.lights = start, walls, lights
        self.case_id = hashlib.sha256(self.image()).hexdigest()

    def image(self):
        pixels = bytearray()
        for y in range(10):
            strip = bytearray()
            for i in range(y * 10, y * 10 + 10):
                code = 3 if i == self.player else 2 if i in self.lights else 1 if i in self.walls else 0
                strip.extend(COLORS[code] * 2 + EDGE)
            pixels.extend(strip * 2 + EDGE * 30)
        return bytes(pixels)

    def step(self, action):
        moves = ADJ[self.player]
        if type(action) is not str or action not in moves or moves[action] in self.walls:
            raise ValueError("blocked move")
        self.player = moves[action]
        self.steps += 1
        self.score -= 1
        if self.player in self.lights:
            self.score += 100
            self.lights.remove(self.player)
        if not self.lights:
            self.status = "won"
        elif self.steps == 30:
            self.status = "lost"


def make(seed, variant):
    rng = random.Random(seed)
    count = 7 if variant == "stress" else 5
    while True:
        cells = rng.sample(range(100), 1 + 22 + count)
        start, walls, lights = cells[0], set(cells[1:23]), set(cells[23:])
        if solvable(start, walls, lights):
            return Game(start, walls, lights)
