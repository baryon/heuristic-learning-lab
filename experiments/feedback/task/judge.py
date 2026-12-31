"""Turn the public Acrobot-v1 observation into six fixed-scale RGB gauges."""
import hashlib
import math

import gymnasium as gym
import numpy as np

SCALES = (1, 1, 1, 1, 4 * math.pi, 9 * math.pi)
TICK = bytes.fromhex("50e4c4")
BG = bytes.fromhex("142437")
BARS = tuple(BG * x + TICK + BG * (256 - x) for x in range(257))


def render(obs):
    return b"".join(BARS[max(0, min(256, 128 + round(128 * float(value) / scale)))]
                    for value, scale in zip(obs, SCALES, strict=True))


class Game:
    def __init__(self, seed, variant):
        if variant not in ("standard", "stress"):
            raise ValueError(variant)
        options = None if variant == "standard" else {"low": -0.3, "high": 0.3}
        self.env = gym.make("Acrobot-v1")
        self.obs, _ = self.env.reset(seed=seed, options=options)
        self.case_id = hashlib.sha256(np.asarray(self.obs, dtype="<f4").tobytes()).hexdigest()
        self.status = "playing"
        self.steps = self.score = 0

    def image(self):
        return render(self.obs)

    def step(self, action):
        if type(action) is not int or action not in (0, 1, 2) or self.status != "playing":
            raise ValueError("expected a legal torque index")
        self.obs, _, reached, truncated, _ = self.env.step(action)
        self.steps += 1
        if reached or truncated:
            self.status = "won" if reached else "lost"
            self.score = 501 - self.steps if reached else 0
            self.env.close()


def make(seed, variant):
    return Game(seed, variant)
