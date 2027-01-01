# Use two inexpensive disjoint cells to identify four beams.
def decide(rgb):
    color = {235: 0, 64: 1, 227: 2}
    value = {63: 5, 85: 7, 110: 9, 165: 10, 216: 11}
    green = rgb[1::3]
    heads = [150 + 150*r for r in range(4)] + [5 + 5*c for c in range(5)]
    pred = [color[green[h]] for h in heads]
    phase = [color.get(green[h+2]) for h in heads]
    k = [green[h+60:h+64].count(255) for h in heads]
    hot = next(r for r in range(4) if green[heads[r]+90] == 118)
    free, edges = [], []
    for r in range(4):
        for c in range(4, 9):
            h = heads[r] + heads[c]
            if green[h+60] in color:
                edges.append((r, c, color[green[h+60]]))
            elif green[h+60] != 255:
                free.append((r, c, value[green[h]]))
    if green[762] == 255:
        r, c, v = min((e for e in free if phase[e[0]] is None and phase[e[1]] is None),
                      key=lambda e: e[2] + 2*(k[e[0]]+k[e[1]]))
        return [0, r, c-4], 'Reveal two uncertain beams at low cost.'
    for _ in edges:
        for r, c, t in edges:
            if phase[r] is not None:
                phase[c] = (t-phase[r]) % 3
            if phase[c] is not None:
                phase[r] = (t-phase[c]) % 3
    def immediate(e):
        r, c, v = e
        if phase[r] is None and phase[c] is None:
            return 0
        certainty = k[r] if phase[r] is None else k[c] if phase[c] is None else 5
        return certainty*(v + 2*(r == hot))
    r, c, v = max(free, key=immediate)
    g = sum(pred[i] if phase[i] is None else phase[i] for i in (r,c)) % 3
    return [1, r, c-4, g], 'Maximize immediate expected points among anchored cells.'
