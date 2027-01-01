def decide(rgb):
    rows, goals = [], []
    for i in range(4):
        rows.append({x for x in range(10) if rgb[60*i+3*x] == 255})
        goals.append({x for x in range(10) if rgb[60*i+30+3*x] == 70})
    hit = [len(rows[i] & goals[i]) for i in range(4)]
    if sum(hit) == 12:
        return 4, "所有凸钉已经对准，保持原位。"
    gains = []
    for i in range(4):
        shifted = {(x + 1) % 10 for x in rows[i]}
        gains.append(len(shifted & goals[i]) - hit[i])
    choices = []
    for i in range(4):
        coupled = 9 in rows[i]
        gain = gains[i] + (gains[(i + 1) % 4] if coupled else 0)
        choices.append((gain, coupled, -hit[i], -i))
    gain, coupled, _, neg_i = max(choices)
    if gain <= 0 and rgb[243] != 240:
        return 4, "最后一步无法增加对准数，保持原位。"
    return -neg_i, "优先增加当步对准数，同分时优先联动。"
