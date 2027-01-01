"""按总对准数从高到低枚举终点，反向验证能否从当前帧抵达。"""
from itertools import product

_order = sorted(product(range(4), repeat=4), key=sum, reverse=True)
_saved = {}


def _prepare(rows, goals, turns):
    masks = []
    choices = []
    cross = []
    for mask, goal in zip(rows, goals):
        values = [[], [], [], []]
        tape = []
        counts = [0]
        for distance in range(turns + 1):
            tape.append(mask)
            values[bin(mask & goal).count("1")].append(distance)
            counts.append(counts[-1] + (mask >> 9))
            mask = (mask << 1) & 1023 | (mask >> 9)
        choices.append(values)
        masks.append(tape)
        cross.append(counts)
    return masks, choices, cross


def _proof(total, left, masks, cross, failed):
    # 记录移动总数，既包括主动拉动，也包括联动。被动位移没有后续联动。
    if not any(total):
        return []
    if max(total) > left or left <= failed.get(total, -1):
        return None
    a, b, c, d = total
    # 一次触发最多省一拉。每带发出的联动既受过齿次数限制，也受下一带总移动限制。
    possible = (min(cross[0][a], b) + min(cross[1][b], c)
                + min(cross[2][c], d) + min(cross[3][d], a))
    if a + b + c + d - possible > left:
        return None
    for i, distance in enumerate(total):
        if not distance:
            continue
        before = list(total)
        before[i] -= 1
        if masks[i][distance - 1] & 512:
            j = (i + 1) % 4
            if before[j] == 0:
                continue
            before[j] -= 1
        before = tuple(before)
        trail = _proof(before, left - 1, masks, cross, failed)
        if trail is not None:
            trail.append((before, i))
            return trail
    failed[total] = left
    return None


def _solve(rows, goals, turns):
    masks, choices, cross = _prepare(rows, goals, turns)
    failed = {}
    for scores in _order:
        sets = [by_score[k] for by_score, k in zip(choices, scores)]
        if not all(sets):
            continue
        for total in product(*sets):
            trail = _proof(total, turns, masks, cross, failed)
            if trail is None:
                continue
            _saved.clear()
            hits = sum(scores)
            for k, (pos, action) in enumerate(trail):
                before = tuple(tape[x] for tape, x in zip(masks, pos))
                _saved[before, goals, turns - k] = action, hits
            end = tuple(tape[x] for tape, x in zip(masks, total))
            for left in range(1, turns - len(trail) + 1):
                _saved[end, goals, left] = 4, hits
            return


def decide(rgb):
    bands = tuple(sum(1 << x for x in range(10) if rgb[b + 3*x] == 255)
                  for b in range(0, 240, 60))
    goals = tuple(sum(1 << x for x in range(10) if rgb[b + 3*x] == 70)
                  for b in range(30, 240, 60))
    turns = rgb[240::3].count(240)
    key = bands, goals, turns
    if key not in _saved:
        _solve(*key)
    act, hits = _saved[key]
    if act == 4:
        return act, "已对准%d处，空等保分。" % hits
    return act, "拉动%d号带，沿逆推路径实现%d处对准。" % (act, hits)
