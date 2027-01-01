def _rectangles(k, board):
    # Upper bound on eight base values, with a penalty for forecast burden.
    # Only static rectangles are compared, irrespective of particular moves.
    result = []
    for mask in range(512):
        rows = [i for i in range(4) if (mask >> i) & 1]
        cols = [j for j in range(5) if (mask >> (4+j)) & 1]
        if len(rows)*len(cols) < 10:
            continue
        row_k = sorted(k[i] for i in rows)
        col_k = sorted(k[j+4] for j in cols)
        burden = sum(5-u for u in row_k[2:] + col_k[2:])
        cells = sorted((board[i][j] for i in rows for j in cols), reverse=True)
        total = sum(cells[:8])
        spread = total/8 - cells[7]
        # A narrow rectangle may rely on retaining cells at the
        # intersections of low-confidence beams. Check how many
        # different rows and columns have a cheap intersection.
        lowrows = [i for i in rows if k[i]<=row_k[1]]
        lowcols = [j for j in cols if k[j+4]<=col_k[1]]
        mr = sorted(min(board[i][j] for j in lowcols) for i in lowrows)
        mc = sorted(min(board[i][j] for i in lowrows) for j in lowcols)
        conflict = max(0, max(mr[1],mc[1])-cells[8])
        conflict += .3*max(0,max(mr[0],mc[0])-cells[-1])
        quality = total - 2*burden + len(rows) - .7*conflict
        result.append((quality, len(rows)+len(cols), spread, burden))
    return sorted(result, reverse=True)


def priority(key, scene):
    k = scene['k']
    board = scene['values']
    rect = _rectangles(k, board)
    peak = rect[0][0]
    compact = max(q for q,n,s,b in rect if n==7)
    wider = max(q for q,n,s,b in rect if n==8)
    gap = peak - rect[1][0]
    lines = list(board) + list(zip(*board))
    strong = [sum(v>=9 for v in line) for line in lines]
    thin = sum((min(line)-5)*(5-u) for u,line in zip(k,lines))
    # Low-confidence beams with few valuable cells can be omitted entirely,
    # or compete for the limited identification slots.
    weak = sum(a for a,u in zip(strong,k) if u==2)
    exposed = sum(min(line)>5 and u==2 for line,u in zip(lines,k))
    close = [s*b/4 for q,n,s,b in rect if peak-q<=2]
    common = .55*(77-compact) + .55*(wider-compact) - .45*gap
    common += .28*(4-weak) - .46*k[:4].count(2) - .24*k[:4].count(4)
    if key=='1':
        # Few cheap cells on uncertain beams, multiple plausible row sets.
        return common + .14*thin + .97*exposed + .4*min(strong[:4])
    # The coefficient change matters most for uneven sets of eight cells.
    sensitivity = max(close)-min(close)
    return common + .5*(wider-compact) + .68*sensitivity + .04*thin + .4*min(strong[4:])

