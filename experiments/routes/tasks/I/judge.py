"""《串珠换纹》主机裁判。"""

import random


_BACKGROUND = b'\x10\x18\x27'
_GRID = b'\x36\x44\x5b'
_PALETTE = (b'\xff\x69\x61', b'\xff\xd1\x66', b'\x40\xd6\xa0', b'\x64\xad\xff')
_PATTERNS = ('111111111', '010111010', '101010101', '111010010')
_HISTORY = (b'\x59\x68\x82', b'\x53\xe4\xe4', b'\xff\x9f\x48')
_LEVEL = (_GRID, b'\x68\x82\x9d', b'\xab\xc0\xdb', b'\xf1\xf5\xff')


def _join(last, prev, bead):
    color = last // 4 == bead // 4
    pattern = last % 4 == bead % 4
    if color == pattern:
        return 0, 0
    link = 1 if color else 2
    return link, 4 if link == prev else 6


def _choose(columns, last, prev, depth):
    best = None
    for i, col in enumerate(columns):
        if not col:
            continue
        bead = col[0]
        link, gain = _join(last, prev, bead)
        value = (6 + depth) * gain
        if depth > 1:
            new = columns[:i] + [col[1:]] + columns[i + 1:]
            value += _choose(new, bead, link, depth - 1)[0]
        key = (value, gain, len(col), -i)
        if best is None or key > best:
            best = key
    if best is None:
        return 0, 0
    return best[0], -best[3]


class _Game:
    __slots__ = ('_initial', '_columns', '_last', '_prev', '_raw', '_steps')

    def __init__(self, beads):
        self._initial = ''.join(format(b, 'x') for b in beads)
        self._last = beads[0]
        self._columns = [list(beads[c + 1::4]) for c in range(4)]
        self._prev = 0
        self._raw = 0
        self._steps = 0

    @property
    def case_id(self):
        return self._initial

    @property
    def family(self):
        return self._initial[:9]

    @property
    def score(self):
        return self._raw * 100 // 96

    @property
    def status(self):
        if self._steps < 16:
            return 'playing'
        return 'won' if self.score >= 75 else 'lost'

    def step(self, action):
        if self._steps >= 16 or type(action) is not int or not 0 <= action < 4:
            raise ValueError('本局已结束或动作无效')
        col = self._columns[action]
        if col:
            bead = col.pop(0)
            self._prev, gain = _join(self._last, self._prev, bead)
            self._raw += gain
            self._last = bead
        self._steps += 1

    def expert(self):
        if self._steps >= 16:
            raise ValueError('本局已结束')
        return _choose(self._columns, self._last, self._prev, 3)[1]

    def image(self):
        pixels = [_BACKGROUND] * (21 * 30)
        for y in range(5, 26):
            for x in range(21):
                if x % 5 == 0 or y % 5 == 0:
                    pixels[y * 21 + x] = _GRID

        def paint(x, y, color, pattern):
            for n, mark in enumerate(pattern):
                if mark == '1':
                    pixels[(y + n // 3 - 1) * 21 + x + n % 3 - 1] = color

        def pearl(x, y, bead):
            color, shape = divmod(bead, 4)
            paint(x, y, _PALETTE[color], _PATTERNS[shape])

        pearl(2, 2, self._last)
        paint(17, 2, _HISTORY[self._prev], _PATTERNS[0])
        for c, col in enumerate(self._columns):
            for r, bead in enumerate(col):
                pearl(2 + 5 * c, 7 + 5 * r, bead)
        for i in range(16):
            pixels[26 * 21 + 2 + i] = _LEVEL[3 if i < self._steps else 0]
            pixels[28 * 21 + 2 + i] = _LEVEL[max(0, min(3, self._raw // 2 - 3 * i))]
        return b''.join(pixels)


def make(seed, variant):
    if variant not in ('standard', 'stress'):
        raise ValueError('未知档位')
    rng = random.Random(seed if seed >= 0 else (1 << 63) - 1 - seed)
    beads = [rng.randrange(16)]
    for _ in range(4):
        colors = list(range(4)) if variant == 'standard' else rng.sample(range(4), 2) * 2
        rng.shuffle(colors)
        beads.extend(4 * color + rng.randrange(4) for color in colors)
    return _Game(beads)
