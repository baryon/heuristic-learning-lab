# Points are in units of four. A terminal win is worth more than the
# largest possible score difference over the entire tree of hidden winds.
PINK = b'\xff\x68\xdb'
WHITE = b'\xff\xff\xff'
GREEN = b'\x80\xfd\x54'
STARS = {b'\xff\xd4\x47': 3, b'\x39\xe1\xff': 2}
WIND = {b'\xff\x71\x7b': -1, b'\xc2\xcd\xe1': 0, b'\x68\xa3\xff': 1}


def index(d, b, u):
    if d < 0:
        d, u = 0, 0
    elif d > 8:
        d, u = 8, 0
    return 12*d + 3*b + u+1


def build(rgb, standard):
    # One integer contains a vector indexed by the uncapped star tally.
    # 0..27 covers all attainable totals. In standard mode concatenate
    # three such vectors for the three possible values of the next wind.
    width = 38 if standard else 48
    block = width * 28
    mask = (1 << block) - 1
    bonus = 25 * (4**8 if standard else 5**9) + 1
    high = sum(1 << (i*width+width-1) for i in range(84 if standard else 28))

    def larger(x, y):
        # Every field has a spare sign bit, so subtraction never borrows
        # from another field. Keep the difference only where x >= y.
        delta = (x | high) - y
        bits = delta & high
        return y + (delta & (bits - (bits >> (width-1))))

    def average(x):
        # Standard mode reveals the following wind before choosing.
        # Use integer weights and omit the common denominator.
        return (x + ((x >> block) << 1) + (x >> (2*block))) & mask

    def tile(c, r):
        k = 288*r + 9*c + 3
        return rgb[k:k+3]

    # After entering row 10 no further wind exists. Only the lowest
    # vector is filled so average() passes this row through unchanged.
    terminal = [sum((min(s, 18) + land*(7 + bonus*(s >= 13))) << (s*width)
                    for s in range(28)) for land in (0, 1)]
    table = [None]*11
    table[10] = [terminal[int(tile(c, 10) == GREEN)] for c in range(9) for _ in range(12)]

    # For each (column, battery), list the reachable indices ordered by
    # final velocity before clipping. Jets ignore wind and initial speed.
    moves = []
    for c in range(9):
        for b in range(4):
            jets = [index(c+2*a, b-1, a) for a in (-1, 0, 1)] if b else []
            normal = [[index(c+w+u, b, u) for u in (-1, 0, 1)] for w in (1, 0, -1)]
            moves.append((jets, normal))

    # table[r] includes rewards from landing on r onward. It is indexed
    # by the arriving state, before the item at that location is taken.
    for r in range(9, 0, -1):
        after = table[r+1]
        pre = []
        for jets, normal in moves:
            if jets:
                i, j, k = jets
                jet = larger(larger(after[i], after[j]), after[k])
            left = middle = right = 0
            for h, (i, j, k) in enumerate(normal):
                common = larger(jet, after[j]) if jets else after[j]
                # Starting at -1 permits -1,0. Starting at +1 permits
                # 0,+1. Starting at 0 permits the union of both sets.
                lo = larger(common, after[i])
                hi = larger(common, after[k])
                both = larger(lo, hi)
                if standard:
                    left = (left << block) | average(lo)
                    middle = (middle << block) | average(both)
                    right = (right << block) | average(hi)
                else:
                    weight = 1 if h == 1 else 2
                    left += weight*lo
                    middle += weight*both
                    right += weight*hi
            pre.extend((left, middle, right))

        # Shift by each star reward. Values beyond the physically
        # attainable tally on this row are never used by earlier rows.
        current = []
        for c in range(9):
            row = pre[c*12:c*12+12]
            item = tile(c, r)
            if item == PINK:
                row = row[3:] + row[-3:]
            elif item in STARS:
                shift = STARS[item]*width
                row = [x >> shift for x in row]
            current.extend(row)
        table[r] = current
    return table, width, block, bonus


policy = None
spent = False


def decide(rgb):
    global policy, spent

    def pixel(x, y=0):
        k = 96*y + 3*x
        return rgb[k:k+3]

    r, c = next((r, c) for r in range(10) for c in range(9)
                if pixel(3*c+1, 3*r or 1) == WHITE)
    b = sum(pixel(x) == PINK for x in range(2, 5))
    v = next(x-28 for x in (27, 28, 29) if pixel(x) == WHITE)
    s = sum(pixel(x) == b'\x39\xe1\xff' for x in range(7, 25))
    standard = pixel(0) == b'\x58\xfb\xb4'
    if policy is None or r == 0:
        policy = build(rgb, standard)
        spent = False
    table, width, block, bonus = policy
    w = WIND[pixel(30, 3*r+3)]
    offset = width*s
    if standard and r < 9:
        offset += (1 + WIND[pixel(30, 3*r+6)]) * block
    options = []
    for j in range(1 + int(b > 0)):
        for a in (0, -1, 1):
            u = a if j else min(1, max(-1, v+a))
            d = c + (2*a if j else u+w)
            dest = index(d, b-j, u)
            value = (table[r+1][dest] >> offset) & ((1 << width)-1)
            options.append((value, [a, j], dest // 12))

    denom = 4**max(0, 8-r) if standard else 5**(9-r)
    best, move, col = max(options, key=lambda o: o[0])
    chance, score = divmod(best, bonus)
    note = '按保胜优先续飞'
    # All values assume strict continuation. A single switch makes this
    # assumption exact for the entire rest of the episode after switching.
    if not spent and denom >= 2048:
        base_chance = chance
        net = 4 * score
        for val, action, dest_col in options:
            wins, points = divmod(val, bonus)
            cost = 2048 * (base_chance - wins)
            if cost <= denom and 4 * points - cost > net:
                net = 4 * points - cost
                chance, score, move, col = wins, points, action, dest_col
        if chance < base_chance:
            spent = True
            note = '本局唯一一次让出少量胜率'
    return move, (f'第{r+1}排目标列{col}，{note}，后续按胜率优先估计'
                  f'胜率{chance/denom:.5%}，均分{4*score/denom:.2f}')
