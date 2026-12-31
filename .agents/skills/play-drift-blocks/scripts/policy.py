"""A deterministic one-piece search over the visible board, without lookahead."""
from functools import lru_cache


@lru_cache(maxsize=128)
def _orientations(piece):
    result, seen = [], set()
    for rotation in range(4):
        shape = tuple(sorted(piece))
        if shape not in seen:
            seen.add(shape)
            width = 1 + max(x for x, y in shape)
            depth = max(y for x, y in shape)
            # Bottom-up bit masks make it cheap to count holes below the surface.
            columns = tuple(sum(1 << (depth - y) for x, y in shape if x == i)
                            for i in range(width))
            floor = tuple((col & -col).bit_length() - 1 for col in columns)
            result.append((rotation, shape, columns, floor, depth))
        bottom = max(y for x, y in shape)
        piece = tuple((bottom - y, x) for x, y in shape)
    return result


def decide(obs):
    grid = obs["grid"]
    height, width = len(grid), len(grid[0])
    cols = [sum(1 << y for y, cell in enumerate(col[::-1]) if cell)
            for col in zip(*grid)]
    tops = [col.bit_length() for col in cols]
    best = None
    for rotation, shape, masks, floor, depth in _orientations(
            tuple(tuple(p) for p in obs["piece"])):
        for x in range(width - len(masks) + 1):
            base = max(tops[x + i] - d for i, d in enumerate(floor))
            if base + depth >= height:
                continue
            after = cols[:]
            for i, mask in enumerate(masks):
                after[x + i] |= mask << base
            full = after[0]
            for mask in after[1:]:
                full &= mask
                if not full:
                    break
            lines = full.bit_count()
            mid = obs["hatch"] - x
            bonus = ((masks[mid] << base) & full).bit_count() if 0 <= mid < len(masks) else 0
            # Remove whole rows from high to low so unprocessed indices stay valid.
            while full:
                bit = 1 << (full.bit_length() - 1)
                full ^= bit
                after = [(col & (bit - 1)) | ((col >> 1) & -bit) for col in after]
            heights = [col.bit_length() for col in after]
            holes = sum(heights) - sum(col.bit_count() for col in after)
            rough = sum(abs(a - b) for a, b in zip(heights, heights[1:]))
            peak = max(heights)
            value = 10 * lines + 3 * bonus - 39 * holes - 4 * rough - 6 * peak - 2 * base - sum(h*h for h in heights) // 3 - 4 * sum(max(0, min(a,c)-b-2) for a,b,c in zip([height]+heights,heights,heights[1:]+[height]))
            rank = (value, -holes, -peak, lines, -rotation, -x)
            if best is None or rank > best[0]:
                best = (rank, x, rotation, shape, height - 1 - base - depth,
                        lines, bonus, holes, rough, peak)
    if best is None:
        raise ValueError("no legal placement")
    _, x, rotation, shape, y, lines, bonus, holes, rough, peak = best
    action = dict(x=x, rotation=rotation, cells=[[x + i, y + j] for i, j in shape])
    reason = (f"选第{x+1}列，顺时针旋转{rotation*90}°。预计消{lines}行，"
              f"中舱加分{bonus*9}，留下{holes}个空洞，最高{peak}层，表面高差总和{rough}。")
    return action, reason
