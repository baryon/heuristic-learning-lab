def priority(key, scene):
    w = scene['stock']
    routes = scene['routes']
    peaks = scene['peaks']
    orders = scene['orders']
    main = [0.0] * 4
    backup = [0.0] * 4
    users = [0] * 4
    demand = []
    for v, (a, b) in enumerate(routes):
        known = sum((1 + 0.14*(g-q-3)) * q / 2 for u,q,g in orders if u == v)
        future = (10 + 4*(v == peaks[0]) + 8*peaks[1:].count(v)) / 7
        load = 1.95 * future + known
        demand.append(load)
        main[a] += load
        backup[b] += load
        users[b] += 1
    pressure = [max(0, x-w[i]) for i,x in enumerate(main)]
    spill = [0.0] * 4
    for v, (a,b) in enumerate(routes):
        spill[b] += 1.5 * demand[v] * pressure[a] / main[a]
    deficit = sum(pressure)
    spare = [i for i in range(4) if main[i] == 0]
    repeat = 3 - len(set(peaks))
    margin = sum(max(g-1.04*q for v,q,g in orders[i:i+2]) for i in (0,2))
    difficulty = (24-sum(w))*.45 + .55*(7-margin) + .85*repeat + .18*(deficit-6)
    difficulty = min(difficulty, 3.1) - .45*max(0,difficulty-3.1)
    if key == '1':
        pinch = max(main[i]/w[i] for i in range(4))
        clash = 0
        for (v,q,g),(u,r,h) in (orders[:2],orders[2:]):
            a,b = routes[v][0], routes[u][0]
            if v != u or q != r:
                clash += (1 if abs((g-q)-(h-r))<=1 else .2) * (
                    .48*abs(q-r) + .4*abs(main[a]/w[a]-main[b]/w[b]))
        return (difficulty + 1.4*bool(spare) + .9*pinch + .4*max(users)
                + .95*clash + .22*sum(max(0,spill[i]-w[i]) for i in spare))
    risk = 0
    for i in range(4):
        early = sum(.5*q for v,q,g in orders if routes[v][1]==i)
        busy = min(1.35, (main[i]+spill[i])/w[i])
        risk += (users[i]**1.5 * (.38+.48*busy) + .13*early) / (1+main[i]/6)
    return difficulty + 1.05*risk + .12*max(backup) + .15*max(spill)

