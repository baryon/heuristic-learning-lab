cells = []
neighbors = []
corners = set()
tables = []
probs = [1/3] + [1/3 + (i+.5)*(.9-1/3)/10 for i in range(10)]
belief = [7/30] + [23/300]*10
last = None
left = 200


def plan(p):
    q = (1-p)/2
    values = [0.0]*63 + [1.0]
    table = [values]
    for _ in range(200):
        new = values.copy()
        for s, west, south, east, north in cells:
            w, d, e, u = values[west], values[south], values[east], values[north]
            h = p*(e if e >= w else w) + q*(u+d)
            v = p*(d if d >= u else u) + q*(w+e)
            new[s] = h if h > v else v
        values = new
        table.append(new)
    return table


def choose(pos):
    depth = min(10, left)
    # j ambiguous observations require j stationary moves at corners.
    region = []
    normal, via = {pos}, set()
    for t in range(depth):
        via |= normal & corners
        region.append(([c for c in cells if c[0] in normal],
                       [c for c in cells if c[0] in via]))
        for area in normal, via:
            area.update([x for s in area for x in neighbors[s] if rgb_safe[x]])

    # At the horizon p is treated as known. Ambiguous likelihood is p+q.
    layer = {}
    for i in range(depth+1):
        row = [0.0]*64
        for p, w, table in zip(probs, belief, tables):
            weight = w*p**i*((1-p)/2)**(depth-i)
            for k, value in enumerate(table[left-depth]):
                row[k] += value*weight
        layer[i,0] = row
    for j in range(1, depth+1):
        if not region[depth-j][1]:
            break
        for i in range(depth+1-j):
            layer[i,j] = [x+y for x,y in zip(layer[i,j-1],layer[i+1,j-1])]
    for t in reversed(range(depth)):
        prev = {}
        for j in range(t+1):
            states = region[t-j][j>0]
            if not states:
                break
            for i in range(t+1-j):
                direct = layer[i+1,j]
                side = layer[i,j]
                new = [0.0]*63 + [direct[63]+2*side[63]]
                for s, w, d, e, u in states:
                    h = side[d]+side[u]
                    v = side[w]+side[e]
                    scores = [direct[w]+h, direct[d]+v, direct[e]+h, direct[u]+v]
                    if s in corners:
                        both = layer[i,j+1][s]
                        adj = neighbors[s]
                        for a, x in enumerate(adj):
                            if x == s:
                                y = adj[a-1]
                                if y == s:
                                    y = adj[(a+1)%4]
                                scores[a] = both+side[y]
                    if t == 0:
                        return scores.index(max(scores))
                    new[s] = max(scores)
                prev[i,j] = new
        layer = prev


rgb_safe = []
def decide(rgb):
    global last, left
    s = rgb[::3].index(80)
    if last is None:
        for i in range(64):
            r, c = divmod(i, 8)
            adj = (i-1 if c else i, i+8 if r < 7 else i,
                   i+1 if c < 7 else i, i-8 if r else i)
            neighbors.append(adj)
            rgb_safe.append(i != 63 and rgb[3*i] != 237)
            if i != 63 and rgb[3*i] != 237:
                cells.append((i, *adj))
                if adj.count(i) == 2:
                    corners.add(i)
        tables.extend(plan(p) for p in probs)
    else:
        old, a = last
        adj = neighbors[old]
        direct = adj[a] == s
        sides = (adj[a-1] == s) + (adj[(a+1)%4] == s)
        for k, p in enumerate(probs):
            belief[k] *= direct*p + sides*(1-p)/2
        total = sum(belief)
        for k in range(len(probs)):
            belief[k] /= total
    a = choose(s)
    last = s, a
    left -= 1
    return a, '向' + '左下右上'[a] + '，综合各直行率的到达概率'
