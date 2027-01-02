_DRIFT = (-2, -2, -1, -1, -1, 1, 1, 1, 2, 2)
_SIGN = (0, 1, -1)
_GAIN = (2, 1, 0, 0, 0, 0, 0, 0, 0, 1)


def _values(b, a, line, future):
    # q 包含谱线漂移与上一拍余振。三种动作分别对应下一拍的三行。
    q = (b + _DRIFT[line] + _SIGN[a]) % 10
    return (
        (5 + line) * _GAIN[b] + future[0][q],
        future[1][(q + 3) % 10],
        future[2][(q - 3) % 10],
    )


def decide(rgb):
    t, b, a = rgb[:3]
    if t == 7:
        return 0, "七束光已全部结束。"
    lines = rgb[4:11]
    # future[上一拍动作][拍初相位] 记录从该拍起可再获得的最高分。
    future = [[0] * 10 for _ in _SIGN]
    for line in reversed(lines[t + 1:]):
        future = [
            [max(_values(phase, prev, line, future)) for phase in range(10)]
            for prev in range(3)
        ]
    line = lines[t]
    values = _values(b, a, line, future)
    best = max(values)
    u = values.index(best)
    if u == 0:
        gain = (5 + line) * _GAIN[b]
        return u, f"本拍采集得{gain}分，含本拍最多可得{best}分。"
    direction = "正向" if u == 1 else "反向"
    phase = (b + _DRIFT[line] + _SIGN[a] + 3 * _SIGN[u]) % 10
    return u, f"{direction}校正使下拍偏差落在第{phase}格，后续最多可得{best}分。"
