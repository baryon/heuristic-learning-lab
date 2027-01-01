"""经纬留色 — 6×6 丝织样布。"""

from random import Random


_W, _H = 46, 30
_THREADS = (
    bytes((246, 101, 105)),
    bytes((30, 193, 162)),
    bytes((255, 198, 76)),
    bytes((146, 132, 248)),
)
_IVORY = bytes((242, 232, 209))
_INK = bytes((20, 27, 48))
_FRAME = bytes((47, 63, 91))
_CLOSED = bytes((105, 126, 153))
_GOLD = bytes((233, 194, 142))


def _weave(cloth, slot, color):
    if slot < 6:
        cloth[6 * slot : 6 * slot + 6] = [color] * 6
    else:
        cloth[slot - 6 :: 6] = [color] * 6


def _rect(image, x, y, w, h, color):
    start = 3 * (y * _W + x)
    strip = color * w
    for _ in range(h):
        image[start : start + len(strip)] = strip
        start += 3 * _W


def _panel(image, x, cloth):
    for pos, color in enumerate(cloth):
        row, col = divmod(pos, 6)
        _rect(image, x + 3 * col, 4 + 3 * row, 2, 2, color)


class _Loom:
    def __init__(self, target, supply, preview):
        self._target = target
        self._supply = supply
        self._preview = preview
        self._cloth = [_IVORY] * 36
        self._slots = [_IVORY] * 12
        self._used = 0
        self.status = "playing"
        self.score = 0
        self.case_id = "/".join(
            "".join("ABCD"[_THREADS.index(c)] for c in part)
            for part in (target, supply)
        )

        image = bytearray(_INK * (_W * _H))
        for x in (2, 25):
            _rect(image, x, 3, 19, 19, _FRAME)
        _rect(image, 4, 24, 37, 4, _FRAME)
        for x in (2, 20):
            for y in (3, 21):
                _rect(image, x, y, 1, 1, _GOLD)
        for x, width in ((3, 4), (8, 1), (10, 3), (14, 1), (16, 4)):
            _rect(image, x, 1, width, 1, _GOLD)
        _panel(image, 3, target)
        self._fixed = image

    def image(self):
        image = self._fixed.copy()
        _panel(image, 26, self._cloth)
        for n in range(6):
            _rect(image, 23, 4 + 3 * n, 1, 2, self._slots[n])
            _rect(image, 26 + 3 * n, 1, 2, 1, self._slots[n + 6])
        for i, color in enumerate(self._supply):
            if i < self._used:
                color = _INK
            elif i >= self._used + self._preview:
                color = _CLOSED
            _rect(image, 5 + 3 * i, 25, 2, 2, color)
            if i == self._used:
                _rect(image, 5 + 3 * i, 28, 2, 1, _GOLD)
        return bytes(image)

    def step(self, action):
        if self.status != "playing":
            raise ValueError("织造已结束")
        if type(action) is not int or not 0 <= action < 12:
            raise ValueError("线位必须是 0 到 11 的整数")
        if self._slots[action] != _IVORY:
            raise ValueError("线位已用")
        color = self._supply[self._used]
        self._slots[action] = color
        _weave(self._cloth, action, color)
        self._used += 1
        self.score = sum(a == b for a, b in zip(self._cloth, self._target))
        if self._used == 12:
            self.status = "won" if self.score >= 32 else "lost"


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("未知难度")
    rng = Random(f"{variant}/{seed}")
    supply = list(_THREADS) * 3
    rng.shuffle(supply)
    slots = list(range(12))
    rng.shuffle(slots)
    target = [_IVORY] * 36
    for action, color in zip(slots, supply):
        _weave(target, action, color)
    return _Loom(target, supply, 5 if variant == "standard" else 2)
