"""纸雕街景灯的内部结构。"""

from itertools import product


def _passes_inspection(table):
    # 每个光源位置都应能调亮度，且至少有一行会在移动时改变明暗趋势。
    turns = False
    for start in range(0, 49, 7):
        row = table[start:start + 7]
        if min(row) == max(row):
            return False
        if (any(p < q for p, q in zip(row, row[1:]))
                and any(p > q for p, q in zip(row, row[1:]))):
            turns = True
    return turns


def laws():
    """依次装配上、下两排，返回所有通过出厂检查的灯。"""
    widths = range(3, 7)
    travel = range(1, 4)
    for d, s, a, b, u, v in product(
        range(-3, 4), range(3, 10), widths, widths, travel, travel
    ):
        table = tuple(
            min(9, max(0, a - u * abs(x - y + d)) + max(0, b - v * abs(x + y - s)))
            for x in range(7)
            for y in range(7)
        )
        if _passes_inspection(table):
            mechanism = (
                f"上排发光区域和窗口各宽{a}，左沿位置分别为"
                f"{u}×x、{u}×(y{-d:+d})。"
                f"下排发光区域和窗口各宽{b}，左沿位置分别为"
                f"−{v}×x、{v}×(y−{s})。"
                "每排只透出发光区域与窗口重叠的部分。"
                "两排重叠宽度之和为亮度，超过9时小表显示9。"
            )
            yield mechanism, table
