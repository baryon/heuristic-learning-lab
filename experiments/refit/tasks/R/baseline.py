from functools import lru_cache


def decide(rgb):
    if rgb[29] != 0:
        return 1, "赛程已结束。"
    gates = tuple((rgb[j] - 128, rgb[j + 1] - 128, rgb[j + 2])
                  for j in range(0, 24, 3))
    t = rgb[24]
    y, v, q = (rgb[j] - 128 for j in (25, 26, 27))

    # 每个状态只保留从这里出发能再取得的最高分和第一档推力。
    @lru_cache(maxsize=None)
    def plan(i, pos, speed, pulse):
        center, field, radius = gates[i]
        best, thrust = 0, 0
        for a in (0, -1, 1):
            nv = max(-2, min(2, speed + a + pulse))
            ny = pos + nv
            offset = abs(ny - center)
            if offset > radius or (i == 7 and nv * field < 0):
                continue
            value = 30 - offset - 3 * abs(a)
            if i == 7:
                value += 15
            else:
                charge = 0 if a == field else field
                value += plan(i + 1, ny, nv, charge)[0]
            if value > best:
                best, thrust = value, a
        return best, thrust

    future, a = plan(t, y, v, q)
    plan.cache_clear()
    u = a + 1
    if future == 0:
        return u, "三档都无法过门，空档滑行。"
    ny = y + max(-2, min(2, v + a + q))
    verb = ("左推", "滑行", "右推")[u]
    if future > 30 * (7 - t):
        return u, f"{verb}到横格{ny:+d}，可完赛并再得{future}分。"
    return u, f"{verb}到横格{ny:+d}，尽量再拿{future}分。"
