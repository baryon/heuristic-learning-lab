"""交错斜门。场景必须先通过通用校验，再调用 scope。"""
import math
import random


_EPS = 1e-9


def _inside(x, low, high):
    return low - _EPS <= x <= high + _EPS


def _shape(segments):
    # 连续同向转弯构成一个弯段。直线和反向转弯都会分开两个弯段。
    first = last = kmax = 0.0
    turns = []
    previous = 0
    for length, turn in segments:
        kmax = max(kmax, abs(turn) / length)
        if turn == 0:
            if not turns:
                first += length
            last += length
        else:
            last = 0.0
            if previous != 0 and (previous > 0) == (turn > 0):
                turns[-1] += turn
            else:
                turns.append(turn)
        previous = turn
    return min(first, last), kmax, turns


def _fits(s, gates, total, shape, wide):
    straight, kmax, turns = shape
    if wide:
        if straight < 0.60 - _EPS or kmax > 0.42 + _EPS or len(turns) > 3:
            return False
        count = (2, 5)
        margins = (1.10, 1.00)
        stagger = (0.00, 0.65)
        spacing = 0.90
        clearance = (0.145, 0.30)
    else:
        if (not _inside(s['width'], 0.96, 1.14)
                or abs(s['offset']) > 0.06 + _EPS
                or abs(s['yaw']) > 0.06 + _EPS):
            return False
        if straight < 0.80 - _EPS or kmax > 0.30 + _EPS:
            return False
        if len(turns) != 2 or turns[0] * turns[1] >= 0:
            return False
        if any(not _inside(abs(t), 0.20, 0.56) for t in turns):
            return False
        count = (3, 4)
        margins = (1.25, 1.15)
        stagger = (0.20, 0.52)
        spacing = 1.15
        clearance = (0.18, 0.25)

    if not count[0] <= len(gates) <= count[1]:
        return False
    if (gates[0][0][0] < margins[0] - _EPS
            or total - gates[-1][1][0] < margins[1] - _EPS):
        return False
    for j, (a, b) in enumerate(gates):
        if a[1] * b[1] >= 0 or not _inside(b[0] - a[0], *stagger):
            return False
        if any(not _inside(abs(d) - r, *clearance) for _, d, r in (a, b)):
            return False
        if j:
            prev_a, prev_b = gates[j - 1]
            if a[0] - prev_b[0] < spacing - _EPS:
                return False
            if not wide and prev_a[1] * a[1] >= 0:
                return False
    return True


def scope(s):
    """返回 core、extra 或 invalid。通用校验独立于本题附加条件。"""
    posts = s['posts']
    if s['paint'] or len(posts) not in (4, 6, 8, 10):
        return 'invalid'
    ordered = sorted(posts, key=lambda p: p[0])
    gates = list(zip(ordered[::2], ordered[1::2]))
    total = math.fsum(length for length, _ in s['segments'])
    shape = _shape(s['segments'])
    if _fits(s, gates, total, shape, False):
        return 'core'
    if _fits(s, gates, total, shape, True):
        return 'extra'
    return 'invalid'


def _road(rng, total, i, extra):
    # 生成时以毫米和毫弧度为单位。判域不要求这一精度。
    if extra:
        n = (1, 0, 3, 2)[i % 4]
        if n == 0:
            cut = total // 2
            return [[cut / 1000, 0.0], [(total - cut) / 1000, 0.0]]
        left, right = rng.randint(720, 1120), rng.randint(720, 1120)
        if n == 1:
            excess = max(0, total - left - right - 5800)
            left += excess // 2
            right += excess - excess // 2
        middle = 0
        minimum, maximum, rate = 180, 480, 39
    else:
        n = 2
        left, right = rng.randint(840, 1250), rng.randint(840, 1250)
        middle = rng.randint(450, 850) if (i ^ (i >> 1)) % 2 else 0
        minimum, maximum, rate = 210, 530, 28

    remainder = total - left - right - middle
    lengths = []
    for j in range(n, 1, -1):
        lo, hi = (28, 37) if j == 3 else (42, 58)
        size = rng.randint(remainder * lo // 100, remainder * hi // 100)
        lengths.append(size)
        remainder -= size
    lengths.append(remainder)
    sign = rng.choice((-1, 1))
    path = [[left / 1000, 0.0]]
    for j, size in enumerate(lengths):
        t = rng.randint(minimum, min(maximum, size * rate // 100))
        path.append([size / 1000, sign * t / 1000])
        sign *= -1
        if middle and j == 0:
            path.append([middle / 1000, 0.0])
    path.append([right / 1000, 0.0])
    return path


def sample(i, extra=False):
    """示例为 sample(0)、sample(1)、sample(2, True)。"""
    if type(i) is not int or i < 0:
        raise ValueError('i must be a nonnegative integer')
    if type(extra) is not bool:
        raise TypeError('extra must be a boolean')
    rng = random.Random(i)
    if extra:
        n = rng.randint(2, 5)
        # 首门齐平或小幅错开，保证样本属于扩展范围。
        margin, gap = {
            2: ((1750, 2200), (2520, 3100)),
            3: ((1440, 1920), (1580, 1980)),
            4: ((1320, 1640), (1140, 1580)),
            5: ((1240, 1490), (1000, 1220)),
        }[n]
        width = rng.randint(850, 1190)
        initial = 78
    else:
        n = 3 + i % 2
        margin, gap = (((1400, 1840), (1420, 1820)) if n == 3 else
                       ((1310, 1650), (1210, 1720)))
        width = rng.randint(970, 1130)
        initial = 58

    side = rng.choice((-1, 1))
    posts = []
    station = rng.randint(*margin)
    for j in range(n):
        if extra:
            shift = rng.randint(0, 580) if j else rng.choice((0, rng.randint(30, 145)))
            side = rng.choice((-1, 1))
        else:
            shift = rng.randint(220, 480)
            side = -side
        for pos, direction in ((station, side), (station + shift, -side)):
            radius = rng.randint(48, 92)
            if extra:
                clear = rng.randint(150, min(290, width // 2 - 2 * radius - 20))
            else:
                clear = rng.randint(185, 245)
            posts.append([pos / 1000, direction * (radius + clear) / 1000, radius / 1000])
        station += shift + (rng.randint(*gap) if j + 1 < n else rng.randint(*margin))
    return {
        'segments': _road(rng, station, i, extra),
        'width': width / 1000,
        'offset': rng.randint(-initial, initial) / 1000,
        'yaw': rng.randint(-initial, initial) / 1000,
        'posts': posts,
        'paint': [],
        'road': [rng.randint(100, 210) / 1000 for _ in range(3)],
        'verge': [rng.randint(250, 470) / 1000 for _ in range(3)],
        'edge': [rng.randint(790, 990) / 1000 for _ in range(3)],
        'sun': rng.randint(1260, 1740) / 1000,
    }
