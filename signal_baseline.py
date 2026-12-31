"""Local-only ablation. Its risk index is a heuristic, not a posterior."""
from fractions import Fraction


def decide(obs):
    board, total = obs["grid"], obs["total"]
    cells = [(r, c) for r, row in enumerate(board) for c in range(len(row))]
    unknown = {p for p in cells if board[p[0]][p[1]] == -1}

    def adjacent(p):
        r, c = p
        return {(r + a, c + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                if (a or b) and (r + a, c + b) in unknown}

    def choose(options):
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
    remaining = unknown - certain
    if not remaining:
        raise ValueError("no compatible live observation")
    if len(certain) == total:
        return probe(choose(remaining), f"全部{total}个隐患已定位，剩余格安全。")

    # Use the most cautious single-clue density at each cell. Do not solve
    # overlapping constraints. For unseen areas, fall back to grid density.
    risk = {}
    for region, n, _, _ in clues:
        open_cells = region - certain
        if open_cells:
            density = Fraction(n - len(region & certain), len(open_cells))
            for p in open_cells:
                risk[p] = max(risk.get(p, 0), density)
    overall = Fraction(total - len(certain), len(remaining))
    lowest = min(risk.get(p, overall) for p in remaining)
    p = choose(p for p in remaining if risk.get(p, overall) == lowest)
    method = "相邻线索的最大剩余密度" if p in risk else "无相邻线索，采用全盘剩余密度"
    return probe(p, f"局部排除未找到安全格。{method}为{lowest}，风险指标最低。")
