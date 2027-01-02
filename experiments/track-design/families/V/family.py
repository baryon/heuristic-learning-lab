"""长短拍回湾。scope 的输入已通过公共校验。"""
import random


def _between(value, low, high):
    # 仅用于由里程、长度和转角计算的量。
    return low - 1e-9 <= value <= high + 1e-9


def _mark_type(marks, extended):
    # marks 已按归一化中点排序，返回该弧的节拍与所在侧。
    if not marks or len(marks) > 2:
        return None
    c, size, side = marks[0]
    if len(marks) == 1 and _between(c, .38, .62) and _between(size, .34, .56):
        return ("long", side)
    if len(marks) == 1 and not extended:
        return None
    slots = set()
    for c, size, sign in marks:
        if side != sign or not _between(size, .12, .24):
            return None
        if _between(c, .20, .32):
            slots.add(0)
        elif _between(c, .68, .80):
            slots.add(1)
        else:
            return None
    if len(slots) == len(marks):
        return ("short", side)
    return None


def _fits(scene, extended):
    seg = scene["segments"]
    if len(seg) not in ((6, 8) if extended else (6,)):
        return False
    if extended:
        straight = (.50, 1.55)
        arc = (.90, 2.25)
        radius = (2.25, 5.20)
        peak = (.30, .71)
        residual = .065
        lateral = (.13, .32)
        stripe = (.012, .060)
        if scene["width"] < .90:
            return False
    else:
        straight = (.70, 1.30)
        arc = (1.16, 2.00)
        radius = (2.50, 4.50)
        peak = (.40, .62)
        residual = .035
        lateral = (.18, .30)
        stripe = (.018, .046)
        if not .98 <= scene["width"] <= 1.16:
            return False
        if abs(scene["offset"]) > .05 or abs(scene["yaw"]) > .055:
            return False
        if not 1.30 <= scene["sun"] <= 1.70:
            return False
        for key, lo, hi in (("road", .11, .19), ("verge", .30, .44),
                            ("edge", .84, .98)):
            if not all(lo <= channel <= hi for channel in scene[key]):
                return False

    for length, turn in (seg[0], seg[-1]):
        if turn != 0 or not straight[0] <= length <= straight[1]:
            return False

    # 先限定各弧几何，再在弧内以局部里程核对条纹，忽略 paint 顺序。
    bands = []
    pos = seg[0][0]
    heading = 0.0
    direction = 1 if seg[1][1] > 0 else -1
    for index, (length, turn) in enumerate(seg[1:-1]):
        if not arc[0] <= length <= arc[1] or turn == 0:
            return False
        if not _between(length / abs(turn), *radius):
            return False
        heading += turn
        if index % 2 == 0:
            if not _between(direction * heading, *peak):
                return False
        else:
            if not _between(heading, -residual, residual):
                return False
            direction = -direction
        bands.append((pos, length, []))
        pos += length

    for begin, end, d, w in scene["paint"]:
        if not (lateral[0] <= abs(d) <= lateral[1] and stripe[0] <= w <= stripe[1]):
            return False
        for start, length, marks in bands:
            if start <= begin and end <= start + length:
                marks.append((((begin + end) / 2 - start) / length,
                              (end - begin) / length, 1 if d > 0 else -1))
                break
        else:
            return False
    for index in range(0, len(bands), 2):
        first = _mark_type(sorted(bands[index][2]), extended)
        second = _mark_type(sorted(bands[index + 1][2]), extended)
        if not first or not second or first[0] == second[0] or first[1] == second[1]:
            return False
    return True


def scope(s):
    if s["posts"]:
        return "invalid"
    if _fits(s, False):
        return "core"
    if _fits(s, True):
        return "extra"
    return "invalid"


def sample(i, extra=False):
    rng = random.Random(i)
    uniform = rng.uniform
    direction = 1 if rng.random() >= .5 else -1
    pairs = 3 if extra and rng.random() >= .45 else 2
    if not extra:
        straight, arc = (.70, 1.30), (1.16, 2.00)
        radius, peak, residual = (2.50, 4.50), (.40, .62), .035
        width, shift, yaw = (.98, 1.16), .05, .055
        lateral, stripe = (.18, .30), (.018, .046)
    else:
        if pairs == 3:
            straight, arc = (.55, .95), (.90, 1.50)
            peak, residual = (.32, .59), .055
        else:
            straight, arc = (.62, 1.38), (1.20, 2.04)
            peak, residual = (.31, .70), .060
        radius = (2.25, 5.20)
        width, shift, yaw = (.90, 1.20), .08, .08
        lateral, stripe = (.13, .32), (.012, .060)

    segments = [[uniform(*straight), 0.0]]
    heading = 0.0
    for _ in range(pairs):
        for target in (direction * uniform(*peak), uniform(-residual, residual)):
            turn = target - heading
            lo = max(arc[0], radius[0] * abs(turn))
            hi = min(arc[1], radius[1] * abs(turn))
            segments.append([uniform(lo, hi), turn])
            heading = target
        direction = -direction
    segments.append([uniform(*straight), 0.0])

    paint = []
    start = segments[0][0]
    # 两组的扩展样本至少缺一短线，确保与核心集合分离。
    omit_pair = rng.randrange(pairs) if extra and pairs == 2 else None
    for k in range(pairs):
        long_arc = rng.randrange(2)
        side = 1 if rng.random() < .5 else -1
        omit = k == omit_pair or (extra and rng.random() < .30)
        for j in range(2):
            length = segments[1 + 2 * k + j][0]
            if j == long_arc:
                slots, sizes = [(.38, .62)], (.34, .56)
            else:
                slots, sizes = [(.20, .32), (.68, .80)], (.12, .24)
                if omit:
                    slots.pop(rng.randrange(2))
            for slot in slots:
                center = uniform(*slot)
                half = uniform(*sizes) / 2
                paint.append([start + (center - half) * length,
                              start + (center + half) * length,
                              side * uniform(*lateral), uniform(*stripe)])
            start += length
            side = -side

    def tint(lo, hi, spread):
        base = uniform(lo + spread, hi - spread)
        return [base + uniform(-spread, spread) for _ in range(3)]

    if extra:
        road = tint(.09, .22, .036)
        verge = tint(.24, .48, .085)
        edge = tint(.78, 1., .055)
        sun = uniform(1.25, 1.75)
    else:
        road = tint(.11, .19, .019)
        verge = tint(.30, .44, .055)
        edge = tint(.84, .98, .025)
        sun = uniform(1.30, 1.70)
    return {"segments": segments, "width": uniform(*width),
            "offset": uniform(-shift, shift), "yaw": uniform(-yaw, yaw),
            "posts": [], "paint": paint, "road": road, "verge": verge,
            "edge": edge, "sun": sun}
