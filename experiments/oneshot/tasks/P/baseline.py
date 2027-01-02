ORDERS = ("0", "1", "2", "01", "02", "10", "12", "20", "21", "*")
PARENTS = ((), (), (), (), (0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (7, 8))
OFFSETS = (0, 3, 6, 9, 12, 15, 18, 24, 27, 36)


def decide(rgb):
    if len(rgb) != 48:
        return 0, "无法读取画面，选择模式 0。"
    pending = []
    for k in OFFSETS:
        digit = rgb[k] // 20 - 1
        if not 0 <= digit <= 9:
            return 0, "无法读取工单，选择模式 0。"
        pending.append(ORDERS[digit][rgb[k + 1] // 100:])

    # 尽量把当前批次装满，同样多时优先交付，再按模式编号选。
    counts = [0, 0, 0]
    deliveries = [0, 0, 0]
    for i, work in enumerate(pending):
        if not work or any(pending[j] for j in PARENTS[i]):
            continue
        for a in range(3):
            if work[0] in ("*", str(a)):
                counts[a] += 1
                deliveries[a] += len(work) == 1
    mode = max(range(3), key=lambda a: (counts[a], deliveries[a]))
    return mode, f"模式 {mode} 可推进 {counts[mode]} 份潮报，本拍交付 {deliveries[mode]} 份。"
