def decide(rgb):
    if len(rgb) != 36 or 255 not in rgb[2:30:3]:
        return 2, "没有当前幕，保留原架。"
    t = rgb[2:30:3].index(255)
    cues = rgb[:30:3]
    stands = rgb[30::3]
    if cues[t] in stands:
        return 2, "架上已有本幕景片，直接放映。"

    # 保留接下来两幕要用的片，再按上一次出场的先后取舍。
    upcoming = cues[t+1:t+3]
    recent = cues[:t+1]
    options = stands + cues[t:t+1]

    def priority(i):
        prop = options[i]
        return prop in upcoming, recent.rfind(bytes([prop]))

    action = min(range(3), key=priority)
    return action, ("调片后替换左架。", "调片后替换右架。", "放映后归库，保留两架。")[action]
