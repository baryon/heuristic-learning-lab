"""Designer-supplied baselines. Never submitted to developers."""
from collections import deque


class Fixed:
    def act(self, x):
        a,b,c,_ = x
        return (a + c + 2 * (b >= 2)) % 4

    def observe(self, x, y):
        return False


class Select(Fixed):
    def __init__(self):
        self.window = deque(maxlen=24)
        self.pick = 0

    def act(self, x):
        raw = super().act(x)
        masks = [0, 1] + [bit for v in x for bit in (v % 2, v // 2)]
        self.candidates = [(raw + 2*m) % 4 for m in masks]
        return self.candidates[self.pick]

    def observe(self, x, y):
        self.window.append([int(v == y) for v in self.candidates])
        scores = list(map(sum, zip(*self.window)))
        self.pick = scores.index(max(scores))
        return self.pick != 0
