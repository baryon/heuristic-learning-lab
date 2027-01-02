from functools import lru_cache


def decide(rgb):
    if len(rgb) != 33:
        return 0, "画面不全，等待"
    start = rgb[30] // 20 - 1
    if not 0 <= start < 10 or rgb[31] == 0:
        return 0, "升降笼不在站，等待"

    people = [v // 80 for v in rgb[:30:3]]
    last = [i + v // 80 - 1 for i, v in enumerate(rgb[1:30:3])]
    state = rgb[2:30:3]
    queue = tuple(i for i, v in enumerate(state) if v == 100)
    if not queue:
        return 0, "队列为空，等待"

    # 拍号和队伍编号均从零开始。q 为上一拍装载后留下的队伍。
    @lru_cache(None)
    def best(t, q, ready):
        if t >= 10:
            return 0, 0
        q = tuple(i for i in q if last[i] >= t)
        if state[t] == 40:
            q += (t,)
        wait_value = best(t + 1, q, True)[0]
        if not ready or not q:
            return wait_value, 0

        load = k = 0
        while k < len(q) and load + people[q[k]] <= 5:
            load += people[q[k]]
            k += 1
        send_value = load + best(t + 1, q[k:], False)[0]
        if send_value >= wait_value:
            return send_value, 1
        return wait_value, 0

    value, action = best(start, queue, True)
    best.cache_clear()
    choice = "发车" if action else "等待"
    return action, f"本拍{choice}，从现在起最多可送走{value}人"
