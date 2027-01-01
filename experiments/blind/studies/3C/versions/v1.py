# Red channels are unique on the published palette.
COL = {246: 0, 30: 1, 255: 2, 146: 3}
SLOT = [3*(46*25+5+3*i) for i in range(12)]
MARK = [3*(46*(4+3*i)+23) for i in range(6)] + [3*(46+26+3*i) for i in range(6)]
FULL = 4095
LOSS = 1 << 56


def prepare(rgb):
    lines = [tuple(COL[rgb[3*(46*(4+3*r)+3+3*j)]] for j in range(6))
             for r in range(6)]
    lines += list(zip(*lines))
    wrong, later, multiplicity = [], [], []
    for i, line in enumerate(lines):
        start = 6 if i < 6 else 0
        wrong.append([sum(1 << (start+j) for j in range(6) if line[j] != c)
                      for c in range(4)])
        # Equal rows or columns are interchangeable. Play low indices first.
        group = [j for j in range(12) if j//6 == i//6 and lines[j] == line]
        later.append(sum(1 << j for j in group if j > i))
        multiplicity.append(sum(1 for j in group if j <= i))
    return wrong, later, multiplicity


def posterior(known, wrong, later, mult):
    # Strip the target in reverse. Each possible color order gets one vote
    # per generating permutation, restoring counts lost to symmetry.
    memo = {(0, 0): {0: 1}}
    def peel(mask, stock):
        key = mask, stock
        if key in memo:
            return memo[key]
        out = {}
        h = mask.bit_count()
        if h <= len(known):
            colors = [(known[h-1], 0)]
        else:
            colors = [(c, stock-(1 << (2*c))) for c in range(4)
                      if (stock >> (2*c)) & 3]
        bits = mask
        while bits:
            b = bits & -bits
            bits -= b
            i = b.bit_length()-1
            if mask & later[i]:
                continue
            for c, rest in colors:
                if mask & wrong[i][c]:
                    continue
                for seq, weight in peel(mask-b, rest).items():
                    code = (seq << 2) + c
                    out[code] = out.get(code, 0) + weight*mult[i]
        memo[key] = out
        return out
    result = peel(FULL, 255 - sum(1 << (2*c) for c in known))
    memo.clear()
    return result


def information(orders, span):
    # At turn h the player can distinguish orders up to h+span.
    # Merge equivalent subtrees, retaining a lookup for each observed prefix.
    nodes = [None]
    lookup = [{} for _ in range(12)]
    intern = {}
    active = {code: (0, weight) for code, weight in orders.items()}
    for h in reversed(range(12)):
        groups = {}
        shift = 2 if h+span < 12 else 0
        for code, child in active.items():
            groups.setdefault(code >> shift, []).append(child)
        active = {}
        for prefix, children in groups.items():
            color = (prefix >> (2*min(11-h, span-1))) & 3
            key = color, tuple(sorted(children))
            idx = intern.get(key)
            weight = sum(w for _, w in children)
            if idx is None:
                intern[key] = idx = len(nodes)
                nodes.append((color, children, weight))
            lookup[h][prefix] = idx
            active[prefix] = idx, weight
    return nodes, lookup


def score_solver(nodes, wrong, later):
    # No reachable win in this subtree. Minimize weighted mismatches
    # without an error budget, using the same information at each move.
    earlier = [sum(1 << j for j, group in enumerate(later) if group & (1 << i))
               for i in range(12)]
    cache = {(0, FULL): (0, -1)}
    def solve(n, mask):
        key = n, mask
        if key in cache:
            return cache[key]
        c, children, mass = nodes[n]
        free = bits = FULL ^ mask
        best = None
        while bits:
            b = bits & -bits
            bits -= b
            i = b.bit_length()-1
            if free & earlier[i]:
                continue
            value = (mask & wrong[i][c]).bit_count() * mass
            if best is not None and value >= best[0]:
                continue
            for child, _ in children:
                value += solve(child, mask | b)[0]
                if best is not None and value >= best[0]:
                    break
            else:
                best = value, i
                if not value:
                    break
        cache[key] = best
        return best
    return solve


def plan(nodes, wrong, later, budget, partial=None):
    # Value at (information node, error allowance, occupied lines) equals
    # total future mismatches over every compatible hidden permutation.
    # Reverse transitions only generate masks with useful continuations.
    cache = {}
    def prev(mask, c):
        key = mask, c
        if key not in cache:
            items = []
            bits = mask
            while bits:
                b = bits & -bits
                bits -= b
                i = b.bit_length()-1
                if mask & later[i]:
                    continue
                d = (mask & wrong[i][c]).bit_count()
                if d <= budget:
                    items.append((mask-b, d, i))
            cache[key] = items
        return cache[key]

    tables = [[{FULL: (0, -1)}]*(budget+1)]
    for c, children, mass in nodes[1:]:
        opts = [{} for _ in range(budget+1)]
        for k in range(budget+1):
            # A single move must work before the next color is revealed.
            child = [(tables[n][k], w, n) for n, w in children]
            if partial:
                masks = set().union(*(t for t, _, _ in child))
            else:
                masks = min((t for t, _, _ in child), key=len)
            for m in masks:
                future = 0
                for table, weight, n in child:
                    if m in table:
                        future += table[m][0]
                    elif partial:
                        future += LOSS*weight + partial(n, m)[0]
                    else:
                        break
                else:
                    for prev_mask, d, i in prev(m, c):
                        if k+d > budget:
                            continue
                        dest = opts[k+d]
                        value = future + d*mass
                        if prev_mask not in dest or value < dest[prev_mask][0]:
                            dest[prev_mask] = value, i
        if not partial and not opts[budget]:
            return None
        tables.append(opts)
    return tables


def decide(rgb):
    global known, prefix, wrong, lookup, policy, left, fallback
    mask = sum(1 << i for i in range(12) if rgb[MARK[i]] != 242)
    h = mask.bit_count()
    if h == 0:
        known, prefix = [], 0
    while len(known) < 12 and rgb[SLOT[len(known)]] in COL:
        c = COL[rgb[SLOT[len(known)]]]
        known.append(c)
        prefix = (prefix << 2) + c
    if h == 0:
        wrong, later, mult = prepare(rgb)
        orders = posterior(known, wrong, later, mult)
        nodes, lookup = information(orders, len(known))
        fallback = None
        left = 0
        policy = plan(nodes, wrong, later, left)
        if policy is None:
            left = 4
            policy = plan(nodes, wrong, later, left)
        if policy is None:
            fallback = score_solver(nodes, wrong, later)
            policy = plan(nodes, wrong, later, left, fallback)
    idx = lookup[h][prefix]
    c = known[h]
    item = policy[idx][left].get(mask) if left >= 0 else None
    if item is None:
        item = fallback(idx, mask)
        reason = "胜局已不可达，最小化余下期望错格，本步锁定错格数 "
    else:
        reason = "对所有可能供线次序逆推，本步锁定错格数 "
    _, i = item
    d = (mask & wrong[i][c]).bit_count()
    left -= d
    return i, reason + str(d)
