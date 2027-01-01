def priority(key, scene):
    water = scene['stock']
    routes = scene['routes']
    peaks = scene['peaks']
    orders = scene['orders']
    main = [0.0] * 4
    side = [0.0] * 4
    visible = [0.0] * 4
    for v, (a, b) in enumerate(routes):
        # Relative call frequency, with more weight on the two later seasons.
        demand = (12 + 4 * (v == peaks[0]) + 10 * peaks[1:].count(v)) / 7
        main[a] += demand
        side[b] += demand
    for v, q, g in orders:
        a, b = routes[v]
        visible[a] += q * (0.3 + 0.1 * (g - q - 2))

    # Score proximity to the cutoff and demand that needs a backup route.
    overload = [max(0, 2 * x - w) for x, w in zip(main, water)]
    premium = sum(max(g - q for v, q, g in orders[i:i+2]) for i in (0, 2))
    estimate = (85.4 + 1.1 * (sum(water) - 24) + 0.8 * (premium - 6.9)
                - 0.37 * (sum(overload) - 5) + 0.8 * (len(set(peaks)) - 2.4))
    proximity = -0.03 * (estimate - 82) ** 2

    if key == '1':
        pressure = max(x + 0.35 * y for x, y in zip(overload, visible))
        shared = max(side) + 0.8 * (peaks[1] == peaks[2])
        return (proximity + 0.22 * pressure + 0.17 * shared
                + 0.42 * (routes[peaks[1]][0] == routes[peaks[2]][0]))

    # A secondary-only reservoir near capacity in expected demand is where
    # lowering the secondary weight most changes its scarcity assessment.
    risk = []
    for i in range(4):
        diverted = sum(overload[a] / max(1, main[a])
                       for a, b in routes if b == i)
        near = abs(2.2 * main[i] + 0.77 * side[i] - water[i])
        risk.append(0.45 * side[i] - 0.25 * near + 0.45 * diverted
                    + 0.6 * (main[i] == 0))
    return proximity + max(risk) + 0.3 * (peaks[1] == peaks[2])
