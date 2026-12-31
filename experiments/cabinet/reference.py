"""F-only simulation and an informed tracker, both without experiments."""
from collections import defaultdict


def update(order, item, rule):
    i = order.index(item)
    if rule == 0:
        return (item,) + order[:i] + order[i+1:]
    pos = 0 if rule == 1 else max(0, i-1)
    row = list(order)
    row[i], row[pos] = row[pos], row[i]
    return tuple(row)


class Fixed:
    def __init__(self):
        self.order = tuple(range(5))

    def decide(self, x, t, left):
        return self.order.index(x), False, x

    def observe(self, x, probe, value):
        self.order = update(self.order, x, 0)
        return False


class Bank:
    def __init__(self):
        self.belief = {(tuple(range(5)), 0): 1.0}
        self.initial = True

    def decide(self, x, t, left):
        p = [0.0]*5
        for (order, rule), weight in self.belief.items():
            p[order.index(x)] += weight
        return p.index(max(p)), False, x

    def observe(self, x, probe, value):
        new = defaultdict(float)
        alt = 0.0
        for (order, rule), weight in self.belief.items():
            if value is not None and order.index(x) != value:
                continue
            for j in range(3):
                mass = weight*(.98 if j == rule else .01)
                new[update(order, x, j), j] += mass
                if j:
                    alt += mass
        total = sum(new.values())
        self.belief = {s:p/total for s,p in new.items()}
        if self.initial and alt > .95*total:
            self.initial = False
            return True
        return False
