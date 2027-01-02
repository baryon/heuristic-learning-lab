ORDERS = ((0,), (1,), (2,), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (None,))
# 第 4 至 9 号的前置报告都是相邻的两份。
DEPENDENCIES = tuple((1 << i, 3 << left)
                     for i, left in enumerate((0, 1, 2, 4, 5, 7), 4))


def decide(rgb):
    if len(rgb) != 48:
        return 0, "无法读取画面，选择模式 0。"
    first = [0, 0, 0]
    last = [0, 0, 0]
    two = one = 0
    for i, pos in enumerate((0, 1, 2, 3, 4, 5, 6, 8, 9, 12)):
        digit = rgb[3 * pos] // 20 - 1
        if not 0 <= digit <= 9:
            return 0, "无法读取工单，选择模式 0。"
        stage = rgb[3 * pos + 1]
        if stage >= 200:
            continue
        order = ORDERS[digit]
        bit = 1 << i
        if len(order) == 2 and stage == 0:
            two |= bit
            first[order[0]] |= bit
        else:
            one |= bit
        for a in range(3):
            if order[-1] in (None, a):
                last[a] |= bit

    # u、v 分别表示还差两道和一道工序的报告集合。
    memo = {(0, 0): (0, 0)}

    def solve(u, v):
        key = (u, v)
        if key in memo:
            return memo[key]
        unlocked = 15
        for bit, parents in DEPENDENCIES:
            if not (u | v) & parents:
                unlocked |= bit
        best = (21, 0)
        for a in range(3):
            begin = unlocked & u & first[a]
            finish = unlocked & v & last[a]
            if begin or finish:
                length, _ = solve(u ^ begin, (v ^ finish) | begin)
                best = min(best, (1 + length, a))
        memo[key] = best
        return best

    cost, mode = solve(two, one)
    return mode, f"先用模式 {mode}，交齐最少还需 {cost} 拍，剩余 {rgb[2] // 20} 拍。"
