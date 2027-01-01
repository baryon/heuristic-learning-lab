"""第 a+10b+100c+1000d 位代表四条花带各自右移 a,b,c,d 格。"""

_UNIT = (1, 10, 100, 1000)
_ALL = (1 << 10000) - 1


def _digits(p):
    # 第零个区间长度 p，每 10p 位重复一次。
    zero = (_ALL // ((1 << (10*p)) - 1)) * ((1 << p) - 1)
    return tuple(zero << (j*p) for j in range(10))


_MASKS = tuple(_digits(p) for p in _UNIT)
_plan = []
_goal = ()
_total = 0


def _advance(group, i):
    p = _UNIT[i]
    wrap = _MASKS[i][9]
    return ((group & (_ALL ^ wrap)) << p) | ((group & wrap) >> (9*p))


def _expand(front, trigger):
    out = 0
    for i, mask in enumerate(trigger):
        linked = front & mask
        # 联动位只取决于动作前的主动行，两行位移可交换顺序。
        out |= _advance((front ^ linked) | _advance(linked, (i+1)%4), i)
    return out


def _select(reached, scores):
    # 按已处理的行的对准总数分桶，排除所有不可达位置。
    buckets = [reached]
    for row in scores:
        following = [0] * (len(buckets)+3)
        for total, group in enumerate(buckets):
            if group:
                for k, subset in enumerate(row):
                    following[total+k] |= group & subset
        buckets = following
    for total in range(12, -1, -1):
        if buckets[total]:
            return buckets[total].bit_length()-1, total


def _retreat(code, i):
    p = _UNIT[i]
    return code - p if code // p % 10 else code + 9*p


def _solve(start, goal, turns):
    trigger, scores, patterns = [], [], []
    exact = 0
    for i, row in enumerate(start):
        lever = 0
        points = [0] * 4
        images = []
        for j, mask in enumerate(_MASKS[i]):
            images.append(row)
            if row & 512:
                lever |= mask
            k = (row & goal[i]).bit_count()
            points[k] |= mask
            if k == 3:
                exact += j*_UNIT[i]
            row = ((row << 1) & 1023) | (row >> 9)
        trigger.append(lever)
        scores.append(points)
        patterns.append(images)
    # 三个凸钉不可能有非平凡旋转周期，因此完全对齐对应唯一状态。
    layers = [1]
    reached = 1
    target = 1 << exact
    for _ in range(turns):
        if reached & target:
            break
        fresh = _expand(layers[-1], trigger) & ~reached
        if not fresh:
            break
        layers.append(fresh)
        reached |= fresh
    if reached & target:
        code, total = exact, 12
    else:
        code, total = _select(reached, scores)

    def image(s):
        return tuple(patterns[i][s // p % 10] for i, p in enumerate(_UNIT))

    while not layers[-1] & (1 << code):
        layers.pop()
    plan = [(image(code), 4)] * (turns-len(layers)+1)
    for layer in reversed(layers[:-1]):
        for i in range(4):
            old = _retreat(code, i)
            # 先还原主动行，才能判断邻行是否也要退格。
            if trigger[i] & (1 << old):
                old = _retreat(old, (i+1)%4)
            if layer & (1 << old):
                plan.append((image(old), i))
                code = old
                break
    return plan, total


def decide(rgb):
    global _plan, _goal, _total
    rows = tuple(sum(1 << x for x in range(10) if rgb[p+3*x] == col)
                 for p, col in zip(range(0, 240, 30), (255, 70)*4))
    state, goal = rows[::2], rows[1::2]
    left = rgb[240:261:3].count(240) + rgb[270:291:3].count(240)
    if left == 0:
        return 4, "本轮已结束。"
    if left == 14 or len(_plan) != left or _goal != goal or _plan[-1][0] != state:
        _plan, _total = _solve(state, goal, left)
        _goal = goal
    _, action = _plan.pop()
    if action == 4:
        return 4, f"空等保持最高的{_total}处对准。"
    linked = f"并带动{(action+1)%4}号" if state[action] & 512 else ""
    return action, f"拉动{action}号{linked}，终局可对准{_total}处。"
