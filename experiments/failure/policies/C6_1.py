from math import exp

remaining = 200
models = []
adj = []

def prepare(red):
    ice = []
    for i in range(64):
        r, c = divmod(i, 8)
        n = (i-1 if c else i, i+8 if r < 7 else i,
             i+1 if c < 7 else i, i-8 if r else i)
        adj.append(n)
        if red[i] != 237 and i != 63:
            ice.append((i, *n))

    # The supplied traces suggest p around .45. Allow for selection
    # of losses and update the shared prior with this game's moves.
    for k in range(-3, 4):
        p = .45 + .03*k
        q = (1-p)/2
        v = [1.]*63 + [0.]
        costs = [v]
        for _ in range(199):
            w = v.copy()
            for i, l, d, r, u in ice:
                a, b, c, e = v[l], v[d], v[r], v[u]
                h = p*(a if a<c else c) + q*(b+e)
                z = p*(b if b<e else e) + q*(a+c)
                w[i] = h if h<z else z
            costs.append(w)
            v = w
        models.append([p, q, exp(-.5*k*k), costs])

def decide(rgb):
    global remaining, last, action
    red = rgb[::3]
    pos = red.index(80)
    if not models:
        prepare(red)
    else:
        n = adj[last]
        straight = n[action] == pos
        slip = (n[action-1] == pos) + (n[(action+1)%4] == pos)
        for m in models:
            m[2] *= straight*m[0] + slip*m[1]

    remaining -= 1
    l, d, r, u = adj[pos]
    risk = [0.]*4
    norm = mean = 0.
    for p, q, weight, costs in models:
        v = costs[remaining]
        a, b, c, e = v[l], v[d], v[r], v[u]
        h, z = q*(b+e), q*(a+c)
        risk[0] += weight*(p*a+h)
        risk[1] += weight*(p*b+z)
        risk[2] += weight*(p*c+h)
        risk[3] += weight*(p*e+z)
        norm += weight
        mean += weight*p
    action = min((1, 2, 0, 3), key=risk.__getitem__)
    last = pos
    return action, '向%s，直行估计%.3f'%('左下右上'[action], mean/norm)
