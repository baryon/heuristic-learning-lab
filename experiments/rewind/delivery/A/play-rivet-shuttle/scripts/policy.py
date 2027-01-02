from functools import lru_cache


def decide(rgb):
    if not isinstance(rgb, bytes) or len(rgb) != 36:
        return 0, "画面不完整，选零号带"

    def read(begin, end):
        return tuple(rgb[k] // 25 for k in range(begin, end, 3)
                     if rgb[k + 2] == 255)

    a, b, c = read(0, 12), read(12, 21), read(24, 33)
    na, nb, nc = len(a), len(b), len(c)
    head, last = rgb[21] // 25, rgb[22] // 80 - 1

    # 从这一帧开始各取 i、j、k 件，且刚从 t 带取过件。
    @lru_cache(None)
    def finish(i, j, k, t):
        if t == 0:
            x = a[i - 1]
        elif t == 1:
            x = b[j - 1]
        else:
            x = c[k - 1]
        if i == na and j == nb and k == nc:
            return 9 - x
        best = 1000
        if i < na:
            best = abs(x - a[i]) + (t != 0) + finish(i + 1, j, k, 0)
        if j < nb:
            cost = abs(x - b[j]) + (t != 1) + finish(i, j + 1, k, 1)
            best = min(best, cost)
        if k < nc:
            cost = abs(x - c[k]) + (t != 2) + finish(i, j, k + 1, 2)
            best = min(best, cost)
        return best

    choices = []
    for lane, parts in enumerate((a, b, c)):
        if parts:
            fee = int(last >= 0 and last != lane)
            now = abs(head - parts[0]) + fee
            rest = finish(int(lane == 0), int(lane == 1), int(lane == 2), lane)
            choices.append((now + rest, lane))
    finish.cache_clear()
    if not choices:
        return 0, "料带已空"
    energy, lane = min(choices)
    return lane, f"先选{lane}号带，装齐并移到出口还需最少{energy}点"
