COLORS = {bytes((255, 0, 0)): 0, bytes((0, 255, 0)): 1,
          bytes((0, 0, 255)): 2, bytes((255, 255, 0)): 3}
NAMES = "红绿蓝黄"


def decide(rgb):
    if not isinstance(rgb, (bytes, bytearray)) or len(rgb) != 75:
        return 0, "图像不完整，向左移动"
    frame = bytes(rgb)
    x = next((i for i in range(4) if any(frame[60+3*i:63+3*i])), 0)
    # 按移动距离、出口编号、料匣编号依次排序。
    choices = []
    for i in range(5):
        for j in (3*i, 15+3*i):
            port = COLORS.get(frame[j:j+3])
            if port is not None:
                choices.append((abs(port - x), port, i))
    if not choices:
        return 0, "没有可分拣的货，向左移动"
    distance, target, slot = min(choices)
    if distance == 0:
        return 2 + slot, f"在{NAMES[x]}色出口送出 {slot} 号匣前件"
    return int(target > x), f"靠近 {slot} 号匣前件可用的{NAMES[target]}色出口"
