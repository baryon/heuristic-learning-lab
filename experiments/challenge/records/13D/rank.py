def priority(key, scene):
    stock = scene["stock"]
    routes = scene["routes"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    # 每村在三段的订单权重之和，基数为3，每逢一次旺季加2。
    primary = [0, 0, 0, 0]
    backup = [0, 0, 0, 0]
    for v, (a, b) in enumerate(routes):
        load = 3 + 2 * peaks.count(v)
        primary[a] += load
        backup[b] += load
    stress = max(x / w for x, w in zip(primary, stock))
    # 仅作副渠的库每次都须多付一单位。其余库缺水时更依赖这些水。
    reliance = sum(1.1 + .045 * y + .32 * (6-w)
                   for x, y, w in zip(primary, backup, stock) if not x)
    score = reliance + 1.25 * (stress-1.5) + .25 * (24-sum(stock))
    score += .24 * (3-len(set(peaks)))
    for i in (0, 2):
        (v, q, g), (u, k, h) = orders[i:i+2]
        # 可牺牲少量报酬换取节水，或两单都挤在负荷高的库。
        if (q-k)*(g-h) > 0 and abs(g-h) <= abs(q-k):
            score += .32
        a, b = routes[v][0], routes[u][0]
        score += .10 * min(primary[a]*q/stock[a], primary[b]*k/stock[b])
        score += .09 * (min(q,k)-1) - .12 * (max(g-q,h-k)-3)
    return score
