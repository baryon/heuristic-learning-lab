def priority(key, scene):
    water = scene["stock"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    main_load = [0.0] * 4
    missing = 0.0
    for v, (main, backup) in enumerate(scene["routes"]):
        seen = sum(row[0] == v for row in orders)
        hot = 4 * peaks.count(v) - 2 * (peaks[0] == v)
        # Blend expected village share with even service for second-order bonuses.
        calls = (10 + 2 * hot) / 7 + seen / 2
        main_load[main] += 2 * (0.70 * calls + 0.30 * 2.4)

        # Approximate scarcity of opportunities to serve this village twice.
        # Discount competing offers on the same day.
        none = (6 / 7) ** (1.7 * (10 - hot)) * (4 / 7) ** (1.7 * hot)
        one = none * 1.7 * ((10 - hot) / 6 + hot * 0.75)
        missing += none * (1 if seen < 2 else 0.4) + one * 0.42 ** seen

    gap = [load - stock for load, stock in zip(main_load, water)]
    imbalance = sum(abs(g) for g in gap) / 2
    crowding = 0.6 * (imbalance - 7) + 0.4 * (max(gap) - 6)
    tradeoffs = 1 + 0.105 * crowding + 0.1 * (main_load.count(0) - 0.75)

    surplus = [price - 0.8 * q for v, q, price in orders]
    quality = 0.25 * sum(surplus) + 0.5 * (max(surplus[:2]) + max(surplus[2:]))
    margin = (4.8 + (sum(water) - 24) + (quality - 7.4)
              - 0.32 * crowding - 6 * (missing - 0.57))
    return tradeoffs / (1 + (margin / 7) ** 2)
