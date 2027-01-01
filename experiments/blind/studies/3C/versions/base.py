# Choose the first action of a best plan for the visible colors.
COL = {246: 0, 30: 1, 255: 2, 146: 3}

def decide(rgb):
    def red(x, y):
        return rgb[3*(46*y+x)]
    used = [red(23,4+3*i) for i in range(6)] + [red(26+3*j,1) for j in range(6)]
    mask = sum(1 << i for i in range(12) if used[i] != 242)
    colors = [COL[p] for i in range(12) if (p := red(5+3*i,25)) in COL]
    match = [[0]*4 for i in range(12)]
    for i in range(6):
        for j in range(6):
            c = COL[red(3+3*j,4+3*i)]
            match[i][c] |= 1 << (6+j)
            match[6+j][c] |= 1 << i
    memo = {}
    def search(m, k):
        if m in memo:
            return memo[m]
        best = (-1, -1)
        if k == len(colors):
            # Give each future line its best possible color for crossings
            # that would be decided against already played lines.
            score = (6-(m & 63).bit_count()) * (6-(m >> 6).bit_count())
            for i in range(12):
                if not (m >> i) & 1:
                    score += max((m & b).bit_count() for b in match[i])
            best = score, -1
        else:
            c = colors[k]
            for i in range(12):
                if (m >> i) & 1:
                    continue
                score = (m & match[i][c]).bit_count() + search(m | (1 << i), k+1)[0]
                if score > best[0]:
                    best = score, i
        memo[m] = best
        return best
    return search(mask, 0)[1], "在可见丝线内搜索，给未揭线位估计最佳颜色"
