def decide(rgb):
    if not isinstance(rgb, bytes) or len(rgb) != 36:
        return 0, "画面不完整，选零号带"
    head = rgb[21] // 25
    last = rgb[22] // 80 - 1
    choices = []
    for lane, size in enumerate((4, 3, 3)):
        start = 12 * lane
        parts = [rgb[k] // 25 for k in range(start, start + 3 * size, 3)
                 if rgb[k + 2] == 255]
        if parts:
            fee = int(last >= 0 and lane != last)
            cost = abs(head - parts[0]) + fee
            choices.append((cost, -len(parts), lane))
    if not choices:
        return 0, "料带已空"
    cost, _, lane = min(choices)
    return lane, f"选{lane}号带，本拍耗能{cost}，同耗优先余件多的带"
