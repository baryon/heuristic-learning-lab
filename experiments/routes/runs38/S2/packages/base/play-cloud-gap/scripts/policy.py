def decide(rgb):
    choice = 0
    best = 0
    for row in range(4):
        start = row * 60
        if rgb[start:start + 3] == b"\xf2\x5f\x5c":
            continue
        value = rgb[start + 15:start + 30].count(b"\xff\xd1\x66")
        if value > best:
            best = value
            choice = row + 1
    if choice == 0:
        return 0, "四机均在冷却，等一拍。"
    return choice, f"{choice} 号机现在可用，本拍可得 {best} 分，取可用机最高分。"
