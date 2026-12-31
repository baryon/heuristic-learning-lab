"""Pure strategy. Only the public grid and the total signal count are inputs."""
from collections import defaultdict
from functools import lru_cache
from math import comb


def decide(obs):
    """Return a legal probe and a short explanation. Call only during play."""
    board, total = obs["grid"], obs["total"]
    cells = [(r, c) for r, row in enumerate(board) for c in range(len(row))]
    unknown = {p for p in cells if board[p[0]][p[1]] == -1}

    def adjacent(p):
        r, c = p
        return {(r + a, c + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                if (a or b) and (r + a, c + b) in unknown}

    def choose(options):
        # Equal risks favor cells with more unrevealed neighbors, then row order.
        return min(options, key=lambda p: (-len(adjacent(p)), p))

    def probe(p, why):
        return {"r": p[0], "c": p[1]}, why

    clues = []
    certain = set()
    for r, c in cells:
        n = board[r][c]
        if n < 0:
            continue
        region = adjacent((r, c))
        if region:
            clues.append((region, n, r, c))
            if len(region) == n:
                certain.update(region)
    for region, n, r, c in clues:
        safe = region - certain
        if safe and len(region & certain) == n:
            return probe(choose(safe), f"第{r+1}行第{c+1}列的{n}个隐患已定位，其余邻格安全。")
    if len(certain) == total and unknown - certain:
        return probe(choose(unknown - certain), f"全部{total}个隐患已定位，剩余格安全。")

    # Count every feasible layout, including the multiplicity of cells that
    # touch no signal. A single global budget couples disconnected regions.
    frontier = sorted(set().union(*(region for region, *_ in clues)) - certain)
    free = unknown - set(frontier) - certain
    need = tuple(n - len(region & certain) for region, n, _, _ in clues)
    budget = total - len(certain)
    size = len(frontier)
    touching = [[j for j, (region, *_) in enumerate(clues) if p in region]
                for p in frontier]
    left = [len(region - certain) for region, *_ in clues]
    limits = []
    for group in touching:
        for j in group:
            left[j] -= 1
        limits.append(tuple(left))

    def branches(i, k, req):
        for bit in (0, 1):
            if not 0 <= k - bit <= size - i - 1 + len(free):
                continue
            rest = list(req)
            for j in touching[i]:
                rest[j] -= bit
                if not 0 <= rest[j] <= limits[i][j]:
                    break
            else:
                yield bit, k - bit, tuple(rest)

    @lru_cache(None)
    def ways(i, k, req):
        if i == size:
            return comb(len(free), k) if not any(req) and 0 <= k <= len(free) else 0
        return sum(ways(i + 1, rem, rest) for _, rem, rest in branches(i, k, req))

    count = ways(0, budget, need)
    if not count or not (frontier or free):
        raise ValueError("no compatible live observation")
    # Prefix multiplicity times suffix count gives each cell's hazard count.
    states = {(budget, need): 1}
    hits = {}
    for i, p in enumerate(frontier):
        following = defaultdict(int)
        hits[p] = 0
        for (k, req), prefix in states.items():
            for bit, rem, rest in branches(i, k, req):
                suffix = ways(i + 1, rem, rest)
                if suffix:
                    following[rem, rest] += prefix
                    hits[p] += bit * prefix * suffix
        states = following
    if free:
        per_cell = sum(prefix * comb(len(free) - 1, k - 1)
                       for (k, _), prefix in states.items() if k)
        hits.update(dict.fromkeys(free, per_cell))
    ways.cache_clear()
    best = min(hits.values())
    p = choose(p for p in hits if hits[p] == best)
    if not best:
        return probe(p, f"符合公开线索的{count}种布局中，该格均安全。")
    return probe(p, f"无确定安全格，选择最低风险格。等可能布局中有{best}/{count}含隐患。")
