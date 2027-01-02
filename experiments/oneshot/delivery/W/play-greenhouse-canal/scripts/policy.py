SUN = (0, 0, 1, 2, 2, 1, 0, 1, 2, 1)
DEMAND = tuple(tuple(4 if i == hot else 1 for i in range(3)) for hot in SUN)


def _search(demand, flow, required, failed, t, a, b, c):
    if t == 7:
        return 0
    state = t, a, b, c
    if a + b + c < required[t] or state in failed:
        return None
    x, y, z = demand[t]
    q = flow[t]
    # 先记无灌溉时的结余，再为选中田补入来水，并按扣水后的上限截断。
    a, b, c = a - x, b - y, c - z
    if a + q >= 0 and b >= 0 and c >= 0:
        if _search(demand, flow, required, failed, t + 1, min(a + q, 10 - x), b, c) is not None:
            return 0
    if a >= 0 and b + q >= 0 and c >= 0:
        if _search(demand, flow, required, failed, t + 1, a, min(b + q, 10 - y), c) is not None:
            return 1
    if a >= 0 and b >= 0 and c + q >= 0:
        if _search(demand, flow, required, failed, t + 1, a, b, min(c + q, 10 - z)) is not None:
            return 2
    failed.add(state)
    return None


def decide(rgb):
    if not isinstance(rgb, (bytes, bytearray)) or len(rgb) != 42 or rgb[10] != 255:
        return 0, "未读到进行中的画面。"
    day = rgb[9] // 30
    if day >= 7:
        return 0, "灌溉期已结束。"
    phase = rgb[11] // 25 % 10
    demand = (DEMAND * 2)[phase:phase + 7]
    water = tuple(rgb[3 * i + 2] // 25 for i in range(3))
    flow = tuple(g // 20 for g in rgb[22::3])

    # 即便没有溢流，今天灌溉前的总存水也必须达到这一数值。
    required = [0] * 8
    for t in range(6, day - 1, -1):
        required[t] = max(0, required[t + 1] + 6 - flow[t])

    failed = set()
    field = _search(demand, flow, required, failed, day, *water)
    if field is None:
        field = min(range(3), key=lambda i: water[i] - demand[day][i])
        return field, "无法保住全部田地，先补今日预计结余最少的田。"
    return field, f"给{field}号田供水后，剩余各天都有可行安排。"
