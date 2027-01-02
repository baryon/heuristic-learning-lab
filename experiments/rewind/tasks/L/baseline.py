"""逐篇比较两栏排完当前稿件后的高度。"""


def decide(rgb):
    if len(rgb) != 60:
        return 0, "画面尺寸有误，选左栏"

    bottom = [0, 0]
    used = set()
    for i in range(10):
        height_code, upper, _ = rgb[3 * i:3 * i + 3]
        h = height_code // 32
        offset = 0 if upper else h - 2
        level, left, _ = rgb[30 + 3 * i:33 + 3 * i]
        if not level:
            break
        column = 0 if left else 1
        y = level // 8 - 1
        bottom[column] = y + h
        used.update((y + offset, y + offset + 1))
    else:
        return 0, "没有待排稿件"

    def cost(column):
        start = bottom[column]
        while start + offset in used or start + offset + 1 in used:
            start += 1
        return start + h, start - bottom[column]

    a, b = cost(0), cost(1)
    choice = 0 if a <= b else 1
    side = "左" if choice == 0 else "右"
    if a[0] == b[0]:
        return choice, f"底边齐平，左留空{a[1]}行，右留空{b[1]}行，选{side}栏。"
    return choice, f"左至第{a[0]}行，右至第{b[0]}行，选{side}栏。"
