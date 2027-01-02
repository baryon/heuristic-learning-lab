COLORS = "红绿蓝"


def decide(rgb):
    if not isinstance(rgb, bytes) or len(rgb) != 36:
        return 0, "未读到完整排程，先做红珠。"
    demand = [(0, 0, 0)] * 2
    for i in range(0, 30, 3):
        order = tuple(x // 85 for x in rgb[i:i + 3])
        if sum(order) != 3:
            return 0, "订单信息有误，先做红珠。"
        demand.append(order)
    stock = tuple(x // 40 for x in rgb[30:33])
    turn, last = rgb[33] // 20, rgb[34] // 85 - 1
    if turn >= len(demand):
        return 0, "本班次已结束。"

    # 深度优先展开所有能交付的后继，记录各路径的第一步。
    stack = [(turn, stock, last, -1)]
    seen = set()
    best_turn, best_action = turn, 0
    while stack:
        t, inv, prev, first = stack.pop()
        if t == len(demand):
            return first, f"本轮做{COLORS[first]}珠，后续可以按时交齐。"
        key = (t, inv, prev)
        if key in seen:
            continue
        seen.add(key)
        if t > best_turn:
            best_turn, best_action = t, first
        r, g, b = demand[t]
        for action in (2, 1, 0):
            after = list(inv)
            made = 4 if prev == action else 2
            after[action] = min(6, after[action] + made)
            remaining = after[0] - r, after[1] - g, after[2] - b
            if min(remaining) >= 0:
                initial = action if first < 0 else first
                stack.append((t + 1, remaining, action, initial))

    return best_action, f"本轮做{COLORS[best_action]}珠，尽量多交几单。"
