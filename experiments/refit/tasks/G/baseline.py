def decide(rgb):
    a, b, c, da, db, dc, cap, target, t, head, status, _ = rgb
    if status:
        return 0, "本轮检修已结束。"
    last = head - 1
    left = 7 - t

    def order(x, y, z, prev):
        # 优先看若移走喷头并释放余压，哪一柜积尘最多。
        risk = (x - 36*(prev == 0), y - 36*(prev == 1), z - 36*(prev == 2))
        return sorted(range(3), key=risk.__getitem__, reverse=True)

    def plan(n, x, y, z, prev):
        # 每次检修连同下一拍的余压最多清走 54。用这个上界排除拍数不足的分支。
        need_a = x + n*da - target - 36*(prev == 0)
        need_b = y + n*db - target - 36*(prev == 1)
        need_c = z + n*dc - target - 36*(prev == 2)
        visits = (max(0, (need_a+53)//54) + max(0, (need_b+53)//54)
                  + max(0, (need_c+53)//54))
        if visits > n:
            return -1
        x += da
        y += db
        z += dc
        ceiling = cap if n > 1 else target
        for u in order(x, y, z, prev):
            pulse = 36 if u != prev else 0
            i = x - 18*(u == 0) - pulse*(prev == 0)
            j = y - 18*(u == 1) - pulse*(prev == 1)
            k = z - 18*(u == 2) - pulse*(prev == 2)
            if i > ceiling or j > ceiling or k > ceiling:
                continue
            if n == 1 or plan(n-1, max(i, 0), max(j, 0), max(k, 0), u) >= 0:
                return u
        return -1

    u = plan(left, a, b, c, last)
    if u < 0:
        u = order(a+da, b+db, c+dc, last)[0]
        reason = "交班已无解，先清理预计积尘最多的柜子"
    elif last < 0:
        reason = "从这台开始，余下排班能满足交班上限"
    elif u == last:
        reason = "继续清理这台，后续仍能按时交班"
    else:
        reason = "移机释放上一柜余压，后续能按时交班"
    return u, "检修" + "甲乙丙"[u] + "柜。" + reason + "。"
