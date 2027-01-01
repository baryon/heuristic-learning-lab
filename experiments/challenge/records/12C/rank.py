def priority(key, scene):
    stock = scene["stock"]
    routes = scene["routes"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    rare = [v for v in range(5) if v not in peaks]
    both = {v for v, q, g in orders[:2]} & {v for v, q, g in orders[2:]}
    # 低库存、旺季集中、开局加价偏低时，更留意胜负线附近的损失。
    markup = sum(g - 2 - q for v, q, g in orders)
    pressure = (24 - sum(stock)) * .45 + (4 - markup) * .21
    pressure += .61 * (3 - len(set(peaks)))
    pressure += .30 * (3 - len({routes[v][0] for v in peaks}))
    # 三段都不旺的村庄，早期大单与小单的取舍，及次日二供的机会。
    risk = 0
    for i, (v, q, g) in enumerate(orders):
        u, t, h = orders[i ^ 1]
        a, b = routes[v]
        light = q > t and g > h
        if q == 3:
            risk += .30 + .32 * light
            if v in rare:
                risk += .90 + .30 * (g == 6) + .27 * (t < q)
            if stock[a] <= 5 or sum(x == a for x, y in routes) >= 2:
                risk += .20
        if q == 2 and v in rare:
            risk += .40
    for v in both:
        if v in rare:
            risk += .72 + .28 * (max(q for u, q, g in orders if u == v) >= 2)
    return pressure + risk
