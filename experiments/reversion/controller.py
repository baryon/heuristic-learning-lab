"""A replayable two-rule controller for use AFTER a clean diagnosis."""
PROBE = (2, 0, 1, 1)
WAIT = 16
VARIANTS = ("original", "lock", "one", "one_check", "two", "two_check")


def outputs(x):
    a, b, c, _ = x
    normal = (a + c + (b & 2)) % 4
    return normal, (normal + 2 * (a >= 2 and c % 2)) % 4


def evidence(x, y):
    f, k = outputs(x)
    if f == k or y not in (f, k):
        return None
    return "K" if y == k else "F"


class Controller:
    def __init__(self, variant, confirmed):
        if variant not in VARIANTS[1:]:
            raise ValueError(variant)
        self.active = "K"
        self.needed = 2 if variant.startswith("two") else 1
        self.locked = variant == "lock"
        self.due = confirmed + WAIT if variant.endswith("_check") else None
        self.count = 0

    def decide(self, x, t, remaining):
        if t == self.due and self.active == "K" and remaining and t < 96:
            return PROBE
        return outputs(x)[self.active == "K"]

    def observe(self, x, y, exact):
        signal = evidence(x, y)
        if self.locked or signal is None:
            return
        if exact or signal == "K":
            self.active = signal
            self.count = 0
        elif self.active == "K":
            self.count += 1
            if self.count >= self.needed:
                self.active = "F"
                self.count = 0
