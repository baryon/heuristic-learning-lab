def priority(key, scene):
    w = scene['stock']
    routes = scene['routes']
    orders = scene['orders']
    primary = [routes[v][0] for v in scene['peaks']]
    reserve = sum(w[i] - 6 for i in primary)
    shared = 3 - len(set(primary))
    need = 0
    premium = 0
    for i in (0, 2):
        pair = orders[i:i+2]
        need += min(q for v, q, g in pair)
        premium += max(g - q - 2 for v, q, g in pair)
    return (57 * (24 - sum(w)) - 65 * reserve + 85 * shared
            + 60 * (need - 3) + 75 * (3 - premium))
