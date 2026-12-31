# Shared movement law inferred from the supplied trajectories.
P = (.3333333333333333, .35, .36, .37, .38, .39, .40, .41, .42, .43, .44, .45, .46)
weights = [.02, .05, .14, .33, .6, .88, 2., .88, .6, .33, .14, .05, .02]
neighbors = {}
plans = {}
step = 0

def plan(p, horizon):
    q = (1-p)/2
    values = [0.]*63 + [1.]
    next_values = values[:]
    actions = [None]
    for _ in range(horizon):
        layer = bytearray(64)
        for i, (left, down, right, up) in neighbors.items():
            l, d, r, u = values[left], values[down], values[right], values[up]
            horizontal = p*(l if l>r else r) + q*(d+u)
            vertical = p*(d if d>u else u) + q*(l+r)
            if horizontal > vertical:
                next_values[i] = horizontal
                layer[i] = 0 if l>r else 2
            else:
                next_values[i] = vertical
                layer[i] = 3 if u>d else 1
        values, next_values = next_values, values
        actions.append(layer)
    return actions

def decide(rgb):
    global step, last, action, weights
    red = rgb[::3]
    pos = red.index(80)
    if step == 0:
        for i, color in enumerate(red):
            if color != 237 and i != 63:
                neighbors[i] = (i-1 if i%8 else i, i+8 if i<56 else i,
                                i+1 if i%8<7 else i, i-8 if i>=8 else i)
    else:
        moves = neighbors[last]
        direct = moves[action] == pos
        side = ((moves[action-1] == pos) + (moves[(action+1)%4] == pos))/2
        weights = [w*(p*direct + (1-p)*side) for p,w in zip(P, weights)]
        total = sum(weights)
        weights = [w/total for w in weights]

    avg = sum(p*w for p,w in zip(P, weights))/sum(weights)
    p = round(avg*200)/200
    remaining = 200-step
    if p not in plans:
        plans[p] = plan(p, remaining)
    action = plans[p][remaining][pos]
    last = pos
    step += 1
    return action, '按估计直行率和剩余步数选择到达概率最高的方向'
