COLORS = "红绿蓝"


def decide(rgb):
    if not isinstance(rgb, bytes) or len(rgb) != 36:
        return 0, "未读到完整排程，先做红珠。"
    start = max(0, rgb[33] // 20 - 2)
    last = rgb[34] // 85 - 1

    # 从当前库存逐单扣减，比较各色最早出现缺口的交付日。
    priority = []
    for color in range(3):
        left = rgb[30 + color] // 40
        due = 10
        for i in range(start, 10):
            left -= rgb[3 * i + color] // 85
            if left < 0:
                due = i
                break
        priority.append((due, left, color != last, color))

    due, left, _, action = min(priority)
    if due == 10:
        return action, f"库存够交余单，补充结余最少的{COLORS[action]}珠。"
    return action, f"按现有库存，第{due + 1}单会缺{-left}颗{COLORS[action]}珠，优先补货。"
