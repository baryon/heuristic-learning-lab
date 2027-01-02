import functools


def decide(rgb):
    marks = rgb[2:30:3]
    if len(rgb) != 36 or 255 not in marks:
        return 2, "没有当前幕，保留原架。"
    start = marks.index(255)
    props = rgb[:30:3]
    fees = rgb[1:30:3]
    left, right = rgb[30::3]
    current = props[start]
    if current == left or current == right:
        return 2, "架上已有本幕景片，直接放映。"

    @functools.cache
    def cost(i, a, b):
        if i == 10:
            return 0
        x = props[i]
        if x == a or x == b:
            return cost(i + 1, a, b)
        return fees[i] // 70 + min(cost(i + 1, x, b),
                                   cost(i + 1, a, x),
                                   cost(i + 1, a, b))

    options = [(current, right), (left, current), (left, right)]
    totals = [fees[start] // 70 + cost(start + 1, a, b) for a, b in options]
    cost.cache_clear()
    action = totals.index(min(totals))
    move = ("换左架", "换右架", "用后归库")[action]
    return action, f"{move}，从本幕到谢幕最低支出 {totals[action]} 枚。"
