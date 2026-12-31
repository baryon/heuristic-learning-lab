# The trajectories provide a common prior, updated with each observed move.
P = (1/3, .345, .36, .375, .4, .425, .45, .5, .6, .7, .8, .9)
weights = [55., 14., 14., 10., 5., 1.4, .5, .08, .01, .006, .003, .001]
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
    p = max(1/3, round(avg, 2))
    remaining = 200-step
    if p not in plans:
        plans[p] = plan(p, remaining)
    action = plans[p][remaining][pos]
    last = pos
    step += 1
    return action, '按估计直行率和剩余步数选择到达概率最高的方向'
