"""Track the two bright markings bounding the current viewing direction."""
import numpy as np


class Driver:
    def __init__(self):
        self.turn = 0.

    def step(self, image):
        xs = np.flatnonzero(image[55].min(axis=1) > 133)
        left = xs[xs < 80]
        right = xs[xs >= 80]
        if len(left) and len(right):
            center = (int(left[-1])+int(right[0])) / 2
            error = (79.5-center) / 80.
            self.turn = .35*self.turn + .65*error
        speed = 8.5 - 3*min(abs(self.turn),1.)
        steer = np.clip(2.35*self.turn, -2.35, 2.35)
        return speed-steer, speed+steer
