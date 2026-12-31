"""Public map, custom RGB display and separate random streams for the map and motion."""
import hashlib

import gymnasium as gym
import numpy as np
from gymnasium.envs.toy_text.frozen_lake import generate_random_map

COLORS = {k: bytes.fromhex(v) for k, v in {
    "F": "203854", "S": "203854", "H": "ed6558", "G": "ffc857", "P": "50e4c4"}.items()}


def layout(seed, stress):
    grid = generate_random_map(size=8, p=.70 if stress else .80, seed=seed >> 63)
    case = hashlib.sha256("".join(grid).encode("ascii")).hexdigest()
    return grid, case


class Game:
    def __init__(self, seed, variant):
        stress, prob = variant
        self.grid, self.case_id = layout(seed, stress)
        self.env = gym.make("FrozenLake8x8-v1", desc=self.grid, success_rate=prob)
        self.pos, _ = self.env.reset(seed=seed % 2**63)
        self.bg = b"".join(COLORS[cell] for cell in "".join(self.grid))
        self.score = 0
        self.status = "playing"

    def image(self):
        k = int(self.pos) * 3
        return self.bg[:k] + COLORS["P"] + self.bg[k+3:]

    def step(self, action):
        if self.status != "playing" or type(action) is not int or action not in range(4):
            raise ValueError("invalid move")
        self.pos, reward, term, trunc, _ = self.env.step(action)
        if term or trunc:
            self.score = int(reward == 1)
            self.status = "won" if self.score else "hole" if term else "expired"
            self.env.close()


make = Game
