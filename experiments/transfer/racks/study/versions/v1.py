def observe(rgb):
    rows = []
    for row in range(6):
        prefix = "ffc857" if row == 0 else "50e4c4"
        colors = []
        for x in range(12):
            i = ((4*row + 1)*36 + 3*x + 1)*3
            colors.append(rgb[i:i+3].hex())
        n = colors.count(prefix)
        if colors != [prefix]*n + ["344960"]*(12-n):
            raise ValueError("invalid bar")
        rows.append(n)
    if not 2 <= rows[0] <= 10:
        raise ValueError("invalid length")
    return rows[0], [12 - n for n in rows[1:]]


def decide(rgb):
    size, free = observe(rgb)
    choices = [(n-size == 1, n-size, i) for i, n in enumerate(free) if n >= size]
    gap, left, best = min(choices)
    rule = "单格空隙已无法避免" if gap else "优先避开单格空隙"
    return best, f"来货 {size} 格，架 {best} 放完余 {left} 格，{rule}"
