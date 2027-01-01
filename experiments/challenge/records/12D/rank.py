def priority(key, scene):
    stock = scene["stock"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    # 用旺季频率和渠道估算各库负担，最轻的一库代表可绕开的余地。
    demands = [0.0] * 4
    for village, (main, secondary) in enumerate(scene["routes"]):
        demand = (12 + 8 * peaks.count(village)) / 7
        demands[main] += 2.2 * demand
        demands[secondary] += .96 * demand
    pressure = min(demands)
    # 库存偏低、加价偏低或旺季集中时，留给失分的空间往往较小。
    extras = [g - q - 2 for _, q, g in orders]
    premium = max(extras[:2]) + max(extras[2:])
    fragility = (.95 * (24 - sum(stock)) + .7 * (2.9 - premium)
                 + 1.05 * (3 - len(set(peaks))))
    overlap = sum(v == peaks[0] for v, q, g in orders)
    tradeoff = 0
    for (v, q, g), (u, h, k) in (orders[:2], orders[2:]):
        tradeoff += .45 * (v != u)
        tradeoff += .5 * ((g - k) * (q - h) > 0 and abs(g - k) <= abs(q - h) + 1)
    return (.48 * min(2, fragility) + .55 * min(6.5, pressure) - .54 * overlap
            + tradeoff + .23 * sum(q == 3 for v, q, g in orders))
