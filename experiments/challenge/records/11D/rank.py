def priority(key, scene):
    stock, routes = scene["stock"], scene["routes"]
    peaks, orders = scene["peaks"], scene["orders"]
    primary = [a for a, b in routes]
    backup = [b for a, b in routes]
    hotmain = [primary[v] for v in peaks]
    hotside = [backup[v] for v in peaks]

    # 水量和订单估计离胜负线有多远。过于缺水时 A 也容易败。
    water = sum(stock)
    margin = sum(max(g - q for _, q, g in orders[i:i+2]) for i in (0, 2))
    has_pair = any(v == z for v, _, _ in orders[:2] for z, _, _ in orders[2:])
    near = (7 - margin) * 0.35 + (not has_pair) * 0.29
    near += 0.38 * (3 - len(set(peaks))) - 0.40 * max(water - 24, 0)
    near -= 0.38 * max(23 - water, 0)
    if key == "1":
        def pressure(i):
            share = primary.count(i)
            peak = hotmain.count(i)
            large = sum(q for v, q, _ in orders if primary[v] == i)
            spread = sum(backup.count(b) == 1 for a, b in routes if a == i)
            return (1.02 * share + 0.79 * peak + 0.11 * large
                    + 0.24 * spread + 0.27 * (6 - stock[i]))
        return near + max(pressure(i) for i in range(4)) + 0.65 * (len(set(primary)) < 4)

    def exposure(i):
        share = backup.count(i)
        if not share:
            return 0
        h = hotside.count(i)
        # 副渠服务多村且这些村的主库也面临争用时，后期更依赖副库。
        crowd = sum(primary.count(a) - 1 + 0.65 * hotmain.count(a)
                    for a, b in routes if b == i)
        early = sum((q + 1) * (1 + 0.18 * (g - q - 3))
                    for v, q, g in orders if backup[v] == i)
        return (1.15 * share + 0.40 * h + 0.25 * crowd + 0.062 * early
                + 0.18 * (6 - stock[i]))
    return near + max(exposure(i) for i in range(4)) + 0.5 * (len(set(backup)) < 4)
