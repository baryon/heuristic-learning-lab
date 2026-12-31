"""Online shelf packing. A shuffled partition guarantees offline feasibility."""
import hashlib
import random

TRIPLES = [(x, y, 12-x-y) for x in range(2, 9) for y in range(2, 11-x)]
PAIRS = [(x, 12-x) for x in range(2, 11)]
ITEM, FILLED, FREE, LINE = map(bytes.fromhex, ("ffc857", "50e4c4", "344960", "101d29"))


class Game:
    status = "playing"
    score = turn = 0

    def __init__(self, sequence):
        self.sequence = sequence
        self.case_id = hashlib.sha256(bytes(sequence)).hexdigest()
        self.free = [12] * 5

    def image(self):
        pixels = bytearray()
        for i, used in enumerate([self.sequence[self.turn]] + [12 - x for x in self.free]):
            color = ITEM if i == 0 else FILLED
            strip = (color * 2 + LINE) * used + (FREE * 2 + LINE) * (12 - used)
            pixels.extend(strip * 3 + LINE * 36)
        return bytes(pixels)

    def step(self, action):
        length = self.sequence[self.turn]
        if type(action) is not int or not 0 <= action < 5 or self.free[action] < length:
            raise ValueError("invalid rack")
        self.free[action] -= length
        self.turn += 1
        self.score += length
        if self.turn == len(self.sequence):
            self.status = "won"
        elif max(self.free) < self.sequence[self.turn]:
            self.status = "lost"


def make(seed, variant):
    rng = random.Random(seed)
    sequence = []
    for i in range(5):
        source = PAIRS if variant == "stress" and i < 3 else TRIPLES
        sequence.extend(rng.choice(source))
    rng.shuffle(sequence)
    return Game(sequence)
