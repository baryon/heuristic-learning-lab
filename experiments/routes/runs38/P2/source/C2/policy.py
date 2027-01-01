"""从起点和高分终点分别出发，求两侧均可到达的中点。"""
_places = (1, 10, 100, 1000)
_all = (1 << 10000) - 1


def _masks(p):
    # 四个十进制数位分别是四行从初始图案起的转数（模十）。
    first = (_all // ((1 << (10*p))-1)) * ((1 << p)-1)
    return tuple(first << (v*p) for v in range(10))


_digits = tuple(_masks(p) for p in _places)
_route = []
_template = ()
_hits = 0


def _shift(group, i, back):
    p = _places[i]
    if back:
        wrapped = group & _digits[i][0]
        return ((group ^ wrapped) >> p) | (wrapped << (9*p))
    wrapped = group & _digits[i][9]
    return ((group ^ wrapped) << p) | (wrapped >> (9*p))


def _next(front, triggers, back):
    result = 0
    for i in range(4):
        both = front & triggers[i]
        moved = _shift(both, (i+1)%4, back)
        result |= _shift((front ^ both) | moved, i, back)
    return result


def _layers(starts, steps, triggers, backward, meet=0):
    group = starts
    reached = starts
    layers = [group]
    for _ in range(steps):
        if reached & meet:
            break
        group = _next(group, triggers, backward) & ~reached
        if not group:
            break
        layers.append(group)
        reached |= group
    return layers, reached


def _follow(point, layers, rows, direction):
    # 从中点分别走向两侧。逆操作时，主动行第零列的凸钉来自第九列。
    actions = []
    while not (layers[-1] & (1 << point)):
        layers.pop()
    for layer in reversed(layers[:-1]):
        for a, p in enumerate(_places):
            old = point // p % 10
            other = point + p*((old+direction)%10 - old)
            if rows[a][old] & (1 if direction < 0 else 512):
                q = _places[(a+1)%4]
                v = point // q % 10
                other += q*((v+direction)%10 - v)
            if layer & (1 << other):
                actions.append(a)
                point = other
                break
    return actions


def _solve(start, goal, budget):
    rows, forwards, backwards = [], [], []
    groups = [_all]
    for i in range(4):
        row = start[i]
        images = []
        on_left = on_right = 0
        amounts = [0]*4
        for digit in _digits[i]:
            images.append(row)
            if row & 512:
                on_right |= digit
            if row & 1:
                on_left |= digit
            amounts[(row & goal[i]).bit_count()] |= digit
            row = (row >> 9) | ((row & 511) << 1)
        rows.append(images)
        forwards.append(on_right)
        backwards.append(on_left)
        more = [0] * (len(groups)+3)
        for k, group in enumerate(groups):
            if group:
                for j, amount in enumerate(amounts):
                    more[k+j] |= group & amount
        groups = more

    half = budget//2
    left, reachable = _layers(1, half, forwards, False)
    for hits in range(12, -1, -1):
        if not groups[hits]:
            continue
        right, possible = _layers(groups[hits], budget-half, backwards, True, reachable)
        mid = (reachable & possible).bit_length()-1
        if mid >= 0:
            first = _follow(mid, left, rows, -1)
            last = _follow(mid, right, rows, 1)
            # 两侧合并为栈，尾端的动作最早执行。
            return [4]*(budget-len(first)-len(last)) + last[::-1] + first, hits


def decide(rgb):
    global _route, _template, _hits
    left = rgb[240:261:3].count(240) + rgb[270:291:3].count(240)
    if not left:
        return 4, "已结束。"
    # 公开规则下全程无扰动。开局或剩余步数不一致时重建计划。
    if left == 14 or len(_route) != left:
        masks = tuple(sum(1 << x for x in range(10) if rgb[30*y+3*x] == color)
                      for y, color in enumerate((255,70)*4))
        _template = masks[1::2]
        _route, _hits = _solve(masks[::2], _template, left)
    a = _route.pop()
    if a == 4:
        return 4, f"保持当前的{_hits}处对准。"
    trigger = f"并联动{(a+1)%4}号" if rgb[60*a+27] == 255 else ""
    return a, f"拉{a}号{trigger}，最终对准{_hits}处。"
