"""枚举剩余稿件的分栏方式，使能完整排入的篇数最多。"""


def search(cards, i, left, right, used):
    h, tab = cards[i]
    # 两栏底边相同时，两个后继局面互为镜像。
    order = (0,) if left == right else ((0, 1) if left < right else (1, 0))
    best, choice = i, order[0]
    for col in order:
        top = right if col else left
        bits = tab << top
        while bits & used:
            top += 1
            bits <<= 1
        bottom = top + h
        if bottom > 29:
            continue
        if i == 9:
            return 10, col
        if col:
            result, _ = search(cards, i + 1, left, bottom, used | bits)
        else:
            result, _ = search(cards, i + 1, bottom, right, used | bits)
        if result > best:
            best, choice = result, col
            if best == 10:
                break
    return best, choice


def decide(rgb):
    if len(rgb) != 60:
        return 0, "画面尺寸有误，选左栏"

    levels = [0, 0]
    occupied = 0
    cards = []
    first = 0
    for j in range(0, 30, 3):
        h = rgb[j] // 32
        if h < 3:
            return 0, "稿件高度有误，选左栏"
        tab = 3 if rgb[j + 1] else 3 << (h - 2)
        cards.append((h, tab))
        if rgb[30 + j]:
            top = rgb[30 + j] // 8 - 1
            if top < 0:
                return 0, "位置有误，选左栏"
            levels[0 if rgb[31 + j] else 1] = top + h
            occupied |= tab << top
            first += 1
    if first == 10:
        return 0, "没有待排稿件"

    score, action = search(cards, first, levels[0], levels[1], occupied)
    return action, f"选择{'右' if action else '左'}栏，全局最多可排入{score}篇。"
