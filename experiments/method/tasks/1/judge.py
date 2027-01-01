"""三角洲供水公约。所有随机抽取均在 make 中完成。"""

import itertools
import json
import random


WIDTH, HEIGHT = 23, 21
DAYS = 12
BACKGROUND, BLANK, WHITE, GREY, WATER, GOLD = map(
    bytes.fromhex, ("10192C", "354560", "F4FAFF", "8495B5", "369BFF", "FFC448")
)
LAKES = tuple(map(bytes.fromhex, ("FF475C", "FFF355", "39EBB0", "9867FF")))
VILLAGES = tuple(map(bytes.fromhex, ("FF8CCC", "FF8A30", "B7EF43", "37DDED", "CBC1FF")))


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("unknown variant")
    rng = random.Random(seed)
    low = 5 if variant == "standard" else 4
    stock = [rng.randrange(low, low + 3) for _ in LAKES]
    pairs = rng.sample(list(itertools.combinations(range(4), 2)), 5)
    routes = [pair if rng.randrange(2) else pair[::-1] for pair in pairs]
    peaks = [rng.randrange(5) for _ in range(3)]
    orders = []
    for peak in peaks:
        bag = (0, 1, 2, 3, 4, peak, peak)
        for _ in range(8):
            village = rng.choice(bag)
            volume = rng.randint(1, 3)
            premium = rng.randrange(3)
            orders.append((village, volume, premium))
    return Game(stock, routes, peaks, orders)


class Game:
    def __init__(self, stock, routes, peaks, orders):
        self.case_id = json.dumps([stock, routes, peaks, orders], separators=(",", ":"))
        self.stock = list(stock)
        self.routes = tuple(map(tuple, routes))
        self.peaks = tuple(peaks)
        self.orders = tuple(map(tuple, orders))
        self.served = [0] * 5
        self.day = 0
        self.score = 0
        self.status = "playing"

    def step(self, action):
        if self.status != "playing" or type(action) is not int or not 0 <= action < 8:
            raise ValueError("expected an integer from 0 to 7 during play")
        if action < 4:
            slot, channel = divmod(action, 2)
            village, volume, premium = self.orders[2 * self.day + slot]
            lake = self.routes[village][channel]
            cost = volume + channel
            if self.stock[lake] < cost:
                raise ValueError("insufficient water")
            self.stock[lake] -= cost
            self.served[village] += 1
            bonus = 7 if self.served[village] == 2 else 0
            self.score = min(100, self.score + 2 + volume + premium + bonus)
        else:
            lake = action - 4
            self.stock[lake] = min(7, self.stock[lake] + 1)
        self.day += 1
        if self.day == DAYS:
            self.status = "won" if self.score >= 81 else "lost"

    def image(self):
        cells = [BACKGROUND] * (WIDTH * HEIGHT)

        def mark(x, y, color):
            pos = WIDTH * y + x
            cells[pos] = cells[pos + 1] = color

        def bar(x, y, width, count, color):
            pos = WIDTH * y + x
            cells[pos:pos + width] = [color] * count + [BLANK] * (width - count)

        for day in range(DAYS):
            cells[day] = VILLAGES[self.peaks[day // 4]]
            cells[WIDTH + day] = GREY if day < self.day else WHITE if day == self.day else BLANK
        bar(13, 0, 10, self.score // 10, GOLD)
        bar(13, 1, 10, self.score % 10, GOLD)

        for lake, level in enumerate(self.stock):
            y = 3 + 2 * lake
            mark(0, y, LAKES[lake])
            bar(3, y, 7, level, WATER)
        for village, (main, side) in enumerate(self.routes):
            y = 3 + 2 * village
            mark(12, y, VILLAGES[village])
            mark(15, y, LAKES[main])
            mark(18, y, LAKES[side])
            bar(21, y, 2, min(2, self.served[village]), GOLD)

        start = self.day * 2
        visible = self.orders[start:start + 4]
        for k, (village, volume, premium) in enumerate(visible):
            y = (13, 15, 18, 20)[k]
            main, side = self.routes[village]
            mark(0, y, WHITE if k < 2 else GREY)
            mark(3, y, VILLAGES[village])
            bar(6, y, 3, volume, WATER)
            bar(10, y, 7, 2 + volume + premium, GOLD)
            mark(18, y, LAKES[main])
            mark(21, y, LAKES[side])
        return b"".join(cells)
