def priority(key, scene):
    water = scene["stock"]
    routes = scene["routes"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    main = len({a for a, b in routes})
    peak_main = len({routes[v][0] for v in peaks})
    backup = sum(water[routes[v][1]] for v in peaks)
    cold = sum(v not in peaks for v, q, g in orders)
    value = [g - .7*q for v, q, g in orders]
    first_two = max(value[:2]) + max(value[2:])

    # 用水量、旺季分散度和可见订单质量粗估两版共同分数水平。
    level = (85.2 + 1.01*(sum(water)-24) + .95*(len(set(peaks))-2.45)
             + .4*(main-3.25) + .3*(peak_main-2.1)
             + .73*(first_two-8.12) + .16*(cold-1.5) + .12*(backup-18))

    # 各库未来十天的预期负荷。即使最闲的库也繁忙时，换源的代价更敏感。
    load = [0.0]*4
    for v, (a, b) in enumerate(routes):
        hot = 2*(peaks[0] == v) + 4*peaks[1:].count(v)
        demand = (10 + 2*hot)/7
        load[a] += 2.2*demand
        load[b] += .96*demand

    # 越接近胜负线，几分改动就可能改变胜负。对改分概率仅做轻微修正。
    return (-(level-80.5)**2/63 + .12*(cold-1.5)
            + .08*(min(load)-4) - .08*(peak_main-2))
