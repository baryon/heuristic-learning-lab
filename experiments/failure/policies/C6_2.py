from math import exp

remaining = 200
adj = []
ice = []
models = []
plans = {}

def prepare(red):
    for i in range(64):
        r, c = divmod(i, 8)
        n = (i-1 if c else i, i+8 if r < 7 else i,
             i+1 if c < 7 else i, i-8 if r else i)
        adj.append(n)
        if red[i] != 237 and i != 63:
            ice.append((i, *n))

    # Approximate uncertainty from the distinct traces, allowing for
    # the selection of losses. Keep ambiguous corner hits separate.
    for k in range(-10, 11):
        p = .47 + .01*k
        models.append([p, (1-p)/2, exp(-.5*(.01*k/.022)**2)])

def plan(p, steps):
    # Use one consistent continuation policy at the current estimate.
    # A table first needed late in the game only needs a short horizon.
    if p not in plans:
        q = (1-p)/2
        v = [1.]*63 + [0.]
        costs = [v]
        for _ in range(steps):
            w = v.copy()
            for i, l, d, r, u in ice:
                a, b, c, e = v[l], v[d], v[r], v[u]
                h = p*(a if a<c else c) + q*(b+e)
                z = p*(b if b<e else e) + q*(a+c)
                w[i] = h if h<z else z
            costs.append(w)
            v = w
        plans[p] = costs
    return plans[p][steps]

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
    mean = sum(p*w for p, q, w in models) / sum(m[2] for m in models)
    p = round(mean, 3)
    q = (1-p)/2
    v = plan(p, remaining)
    a, b, c, e = (v[j] for j in adj[pos])
    h, z = q*(b+e), q*(a+c)
    risk = (p*a+h, p*b+z, p*c+h, p*e+z)
    action = min((1, 2, 0, 3), key=risk.__getitem__)
    last = pos
    return action, '向%s，直行估计%.3f'%('左下右上'[action], p)
