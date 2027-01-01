"""棱镜合光的单局裁判。"""
import json
import random


_INK = bytes.fromhex("0B1020")
_DIM = bytes.fromhex("30394D")
_WHITE = bytes.fromhex("FFFFFF")
_GREEN = bytes.fromhex("41EA82")
_ORANGE = bytes.fromhex("FF763D")
_PHASE = tuple(bytes.fromhex(s) for s in ("24EBFF", "FF409A", "FFE342"))
_VALUE = {v: bytes.fromhex(s) for v, s in (
    (5, "263F75"), (7, "3455B2"), (9, "576EEC"), (10, "98A5FF"), (11, "D0D8FF")
)}
_WIDTH = 30
_HEIGHT = 30
_TURNS = 10
_WIN = 78


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("unknown variant")
    rng = random.Random(seed)
    values = [5] * 4 + [7] * 6 + [9] * 4 + [10] * 2 + [11] * 4
    rng.shuffle(values)
    confidence = ([2] * 2 + [3] * 4 + [4] * 3 if variant == "standard"
                  else [2] * 4 + [3] * 4 + [4])
    rng.shuffle(confidence)
    forecasts = [rng.randrange(3) for _ in range(9)]
    phases = []
    for forecast, level in zip(forecasts, confidence):
        if rng.randrange(5) < level:
            phases.append(forecast)
        else:
            phases.append((forecast + rng.choice((1, 2))) % 3)
    bright_rows = [rng.randrange(4) for _ in range(_TURNS)]
    return _Game(variant, values, confidence, forecasts, phases, bright_rows)


def rebuild(case_id):
    """按本裁判生成的 case_id 还原开局。"""
    return _Game(*json.loads(case_id))


class _Game:
    def __init__(self, variant, values, confidence, forecasts, phases, bright_rows):
        self.case_id = json.dumps(
            [variant, values, confidence, forecasts, phases, bright_rows],
            separators=(",", ":"),
        )
        self._variant = variant
        self._values = values
        self._confidence = confidence
        self._forecasts = forecasts
        self._phases = phases
        self._bright_rows = bright_rows
        self._revealed = set()
        self._used = {}
        self._probes = 2
        self.score = 0
        self.status = "playing"

    def step(self, action):
        if self.status != "playing":
            raise ValueError("game over")
        if (type(action) is not list or len(action) not in (3, 4)
                or any(type(x) is not int for x in action)):
            raise ValueError("expected an integer array")
        kind, r, c = action[:3]
        if not (0 <= r < 4 and 0 <= c < 5):
            raise ValueError("out of bounds")
        index = 5 * r + c
        if index in self._used:
            raise ValueError("cell already used")
        turn = len(self._used)
        if kind == 0 and len(action) == 3 and self._probes:
            self._probes -= 1
            self._revealed.update((r, 4 + c))
            self._used[index] = None
            points = 4
        elif kind == 1 and len(action) == 4 and 0 <= action[3] < 3:
            actual = (self._phases[r] + self._phases[4 + c]) % 3
            guess = action[3]
            self._used[index] = (actual, guess)
            bonus = 2 if r == self._bright_rows[turn] else 0
            points = self._values[index] + bonus if actual == guess else 0
        else:
            raise ValueError("invalid action or no probes left")
        self.score = min(100, self.score + points)
        if turn + 1 == _TURNS:
            self.status = "won" if self.score >= _WIN else "lost"

    def image(self):
        frame = bytearray(_INK * (_WIDTH * _HEIGHT))

        def rect(x, y, w, h, color):
            line = color * w
            for row in range(y, y + h):
                start = 3 * (row * _WIDTH + x)
                frame[start:start + len(line)] = line

        def bar(x, y, w, h, count):
            rect(x, y, count, h, _WHITE)
            rect(x + count, y, w - count, h, _DIM)

        turn = len(self._used)
        bright = self._bright_rows[turn] if turn < _TURNS else None
        rect(0, 0, 4, 2, _GREEN if self._variant == "standard" else _ORANGE)
        rect(0, 2, 4, 2, {"playing": _DIM, "won": _GREEN, "lost": _ORANGE}[self.status])
        for i, forecast in enumerate(self._forecasts):
            x, y = (0, 5 + 5 * i) if i < 4 else (5 + 5 * (i - 4), 0)
            rect(x, y, 2, 2, _PHASE[forecast])
            rect(x + 2, y, 2, 2, _PHASE[self._phases[i]] if i in self._revealed else _DIM)
            bar(x, y + 2, 4, 1, self._confidence[i])
            if i == bright:
                rect(x, y + 3, 4, 1, _ORANGE)

        for index, value in enumerate(self._values):
            r, c = divmod(index, 5)
            x, y = 5 + 5 * c, 5 + 5 * r
            rect(x, y, 4, 4, _VALUE[value])
            if index in self._used:
                result = self._used[index]
                if result is None:
                    rect(x, y + 2, 4, 2, _WHITE)
                else:
                    actual, guess = result
                    rect(x, y + 2, 2, 2, _PHASE[actual])
                    rect(x + 2, y + 2, 2, 2, _PHASE[guess])

        bar(0, 25, 10, 4, turn)
        bar(12, 25, 2, 4, self._probes)
        bar(18, 25, 10, 2, self.score // 10)
        bar(18, 27, 10, 2, self.score % 10)
        return bytes(frame)
