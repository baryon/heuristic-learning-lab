import random


class _Night:
    def __init__(self, variant, events):
        self.variant = variant
        self.events = events
        self.t = 0
        self.cool = (0, 0, 0, 0)
        self.score = 0
        self.status = "playing"
        self._case_id = variant + "-" + "".join(str(v) for row in events for v in row)

    @property
    def case_id(self):
        return self._case_id

    def step(self, action):
        if self.status != "playing" or type(action) is not int or not 0 <= action <= 4:
            raise ValueError("当前无法执行该动作")
        remaining = [max(c - 1, 0) for c in self.cool]
        if action and self.cool[action - 1] == 0:
            self.score += self.events[self.t][action - 1]
            remaining[action - 1] = action
        self.cool = tuple(remaining)
        self.t += 1
        if self.t == 20:
            self.status = "won" if self.score >= 76 else "lost"

    def image(self):
        dark = b"\x10\x1b\x30"
        white = b"\xfa\xfa\xfa"
        stripe = white if self.variant == "standard" else b"\xbc\x83\xfa"
        sky = (b"\xff\xd1\x66", b"\x3e\xd9\xd0", b"\x60\x9a\xf8")

        def bar(length, count, color):
            return color * count + dark * (length - count)

        out = bytearray()
        for i, count in enumerate(self.cool):
            out.extend(bar(4, count, b"\xf2\x5f\x5c"))
            out.extend(stripe)
            for dt, color in enumerate(sky):
                k = self.t + dt
                out.extend(bar(5, self.events[k][i] if k < 20 else 0, color))
        out.extend(bar(20, self.t, white))
        out.extend(bar(100, self.score, b"\x61\xd9\x95"))
        return bytes(out)


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("档位无效")
    rng = random.Random(seed)
    rows = []
    for _ in range(20):
        if variant == "stress" and rng.randrange(4) == 0:
            row = (rng.randrange(1, 6),) * 4
        else:
            row = tuple(rng.randrange(1, 6) for _ in range(4))
        rows.append(row)
    return _Night(variant, tuple(rows))
