"""Ground-plane projection of the external contour at multiple distances."""
from math import cos, sin, tan
import numpy as np

F = 80/tan(.84)
C, S = cos(.23), sin(.23)


class Driver:
    def step(self, rgb):
        mask = np.all(rgb[49:63] >= 128, axis=2)
        estimates = []
        for row, line in enumerate(mask,49):
            columns = np.flatnonzero(line)
            if len(columns)<2:
                continue
            l,r = map(float,(columns[0],columns[-1]))
            if l<1 or r>158:
                continue
            h = (row-59.5)/F
            z = .124/(S+C*h)
            width = (r-l)*z/F
            if .79 <= width <= 1.34:
                x = .112 + z*(C-S*h)
                y = z*(79.5-(r+l)/2)/F
                estimates.append(2*y/(x*x+y*y))
        if estimates:
            estimates.sort()
            k = estimates[len(estimates)//2]
        else:
            k = 0.
        k = min(3.,max(-3.,k))
        return 7*(1-.084*k),7*(1+.084*k)
