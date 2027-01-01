def priority(key, scene):
    stock = scene['stock']
    routes = scene['routes']
    orders = scene['orders']
    peaks = scene['peaks']
    primary = [0.0] * 4
    secondary = [0.0] * 4
    for v, (a, b) in enumerate(routes):
        # 十个未知日的村庄需求，向平均水平收缩以反映二供奖励。
        demand = (10 + 4 * (v == peaks[0]) + 8 * peaks[1:].count(v)) / 7
        demand = 0.75 * demand + 0.5 + 0.25 * sum(x == v for x, q, g in orders)
        primary[a] += demand
        secondary[b] += demand

    only = primary.count(0)
    spread = (sum((x - 3) ** 2 for x in primary) / 4) ** 0.5
    spread2 = (sum((x - 3) ** 2 for x in secondary) / 4) ** 0.5
    short = sum(max(0, 1.95 * x - w) for x, w in zip(primary, stock))
    premium = sum(g - q - 2 for v, q, g in orders)
    water = sum(stock) - 24
    margin = (4.9 + 1.05 * water - 0.16 * (short - 5)
              + 0.65 * (1 - only) + 0.41 * (premium - 4)
              + 0.85 * (len(set(peaks)) - 2.45))
    near = 1 / (1 + (margin / 6) ** 2)

    if key == '1':
        exposure = (0.7 + 0.18 * min(only, 1)
                    + 0.17 * (spread - 1.8) + 0.12 * (spread2 - 1.8)
                    + 0.065 * water)
    else:
        # 以各库需求与存量的关系估算副渠权重变动对局部水价的影响。
        changes = []
        for x, y, w in zip(primary, secondary, stock):
            prices = []
            for weight in (0.96, 0.55):
                load = 0.77 * (2.2 * x + weight * y)
                gap = load - w + 1.3
                prices.append(0.5 + 0.5 * gap / (gap * gap + 1.34 * load) ** 0.5)
            changes.append(prices[0] - prices[1])
        contrast = sum(abs(changes[a] - 1.5 * changes[b]) for a, b in routes) / 5
        exposure = (0.39 + 1.4 * contrast + 0.14 * (spread2 - 1.8)
                    + 0.13 * min(only, 1) + 0.035 * water)
    return near * max(0.22, exposure)

