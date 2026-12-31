cells = []
neighbors = []
policies = {}
belief = {1/3: 7, **{i/40: 1 for i in range(14, 37)}}
last = None
left = 200


def plan(p):
    q = (1-p)/2
    values = [0.0]*63 + [1.0]
    table = [None]
    for t in range(left):
        new = values.copy()
        moves = bytearray(64)
        for s, west, south, east, north in cells:
            w, d, e, u = values[west], values[south], values[east], values[north]
            horizontal = p*(e if e >= w else w) + q*(u+d)
            vertical = p*(d if d >= u else u) + q*(w+e)
            if horizontal > vertical:
                new[s] = horizontal
                moves[s] = 2 if e >= w else 0
            else:
                new[s] = vertical
                moves[s] = 1 if d >= u else 3
        values = new
        table.append(moves)
    return table


def decide(rgb):
    global last, left
    s = rgb[::3].index(80)
    if last is None:
        for i in range(64):
            r, c = divmod(i, 8)
            adj = (i-1 if c else i, i+8 if r < 7 else i,
                   i+1 if c < 7 else i, i-8 if r else i)
            neighbors.append(adj)
            if i != 63 and rgb[3*i] != 237:
                cells.append((i, *adj))
    else:
        old, a = last
        adj = neighbors[old]
        direct = adj[a] == s
        sides = (adj[a-1] == s) + (adj[(a+1)%4] == s)
        for p in belief:
            belief[p] *= direct*p + sides*(1-p)/2

    total = sum(belief.values())
    mean = sum(p*w for p, w in belief.items())/total
    spread = (sum(w*(p-mean)**2 for p, w in belief.items())/total)**0.5
    estimate = max(0.335, round((mean-0.3*spread)*100)/100)
    if estimate not in policies:
        policies[estimate] = plan(estimate)
    a = policies[estimate][left][s]
    last = s, a
    left -= 1
    return a, '向' + '左下右上'[a] + '，估计直行率%.2f' % estimate
