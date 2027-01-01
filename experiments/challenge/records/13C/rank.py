def priority(key, scene):
    stock = scene["stock"]
    routes = scene["routes"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    mains = [a for a, b in routes]
    peak_mains = [mains[v] for v in peaks]
    prefix_mains = [mains[v] for v, q, g in orders]
    coverage = len(set(mains))
    concentrated = len(set(peak_mains)) == 1
    later = peak_mains[1] == peak_mains[2]

    # 以剩余十天的旺季长度和头两天可见订单估计各主渠的用水压力。
    load = [0.0] * 4
    for v, (a, b) in enumerate(routes):
        hot = 2 * (peaks[0] == v) + 4 * peaks[1:].count(v)
        load[a] += 2 * (10 + 2 * hot) / 7
    for v, q, g in orders:
        load[mains[v]] += q / 2
    pressure = sum(max(0, d - w) for d, w in zip(load, stock))
    bottleneck = max(d - w for d, w in zip(load, stock))
    conflict = sum(prefix_mains[i] == prefix_mains[i + 1] for i in (0, 2))
    markup = sum(g - q - 2 for v, q, g in orders)

    # 旺季挤在相同主渠时，水量不宽裕又缺少高加价单，副渠损耗更可能决定胜负。
    return (1.45 * concentrated + 0.38 * later + 0.46 * (4 - coverage)
            + 0.075 * pressure + 0.08 * bottleneck + 0.41 * conflict
            + 0.32 * min(2.5, 24 - sum(stock)) + 0.19 * (4 - markup))
