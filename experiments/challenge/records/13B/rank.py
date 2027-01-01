def priority(key, scene):
    water = scene["stock"]
    routes = scene["routes"]
    peaks = scene["peaks"]
    orders = scene["orders"]
    primary = [pair[0] for pair in routes]
    hot = [primary[v] for v in peaks]
    load = [0.0]*4
    for v, (a,b) in enumerate(routes):
        days = 4*peaks.count(v) - 2*(v == peaks[0])
        calls = (10+2*days)/7 + 0.5*sum(i == v for i,q,g in orders)
        load[a] += 2*calls
    pressure = [max(0, x-w) for x,w in zip(load,water)]
    forced = sum(pressure)
    premium = sum(g-2-q for v,q,g in orders)
    scarce = 24 - sum(water)
    conflict = sum(1 for i in range(3) for j in range(i) if hot[i] == hot[j])
    unserved = 4 - len(set(primary))
    repeat = 3 - len(set(peaks))
    # 同一水库承接多村主渠，水量不足时昂贵的副渠会挤占后期余量。
    pressure_score = 0.32*max(pressure) + 0.19*forced + 0.65*conflict + 1.25*unserved
    early = 0
    for i in (0,2):
        v,q,g = orders[i]
        u,r,f = orders[i+1]
        early += 0.28*(min(q,r)-1) + 0.18*(max(q,r)-2)
        if (q-r)*(g-f)>0 and abs(g-f)==1:
            early += 0.42
    # 总量稍紧、早期溢价低时，比分更可能落在胜负线附近。
    return pressure_score + early + 0.48*repeat + 0.5*min(2,scarce) + 0.34*(4-premium)
