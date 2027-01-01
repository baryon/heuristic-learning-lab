def _features(s):
    v, k = s['values'], s['k']
    blocks=[]
    for m in range(512):
        nr, nc = (m & 15).bit_count(), (m >> 4).bit_count()
        if (nr,nc) not in ((3,4),(4,3),(2,5),(3,5),(4,4)):
            continue
        R = [i for i in range(4) if m & (1 << i)]
        C = [j for j in range(5) if m & (16 << j)]
        top = sorted(((v[i][j],i,j) for i in R for j in C),reverse=True)[:8]
        value = sum(x for x,i,j in top)
        floor = top[-1][0]
        crowd = sum(sum(i==r for x,i,j in top)**2 for r in R)
        # Number of reliability points lost to forecasts when two of each
        # kind are exempt, plus cost if covering weak beams consumes high cells.
        rlow = sorted(k[i] for i in R)[1]
        clow = sorted(k[j+4] for j in C)[1]
        risk = sum(5-t for t in sorted(k[i] for i in R)[2:]+sorted(k[j+4] for j in C)[2:])
        cheap = [(v[i][j],i,j) for i in R for j in C if k[i]<=rlow and k[j+4]<=clow]
        scarce = 0
        for i in R:
            if k[i] < rlow:
                scarce += max(0,min(x for x,r,c in cheap if r==i)-floor)
        for j in C:
            if k[j+4] < clow:
                scarce += max(0,min(x for x,r,c in cheap if c==j)-floor)
        scarce += max(0,sorted(cheap)[1][0]-floor)
        margin = value - .25*(crowd-16) - 1.9*risk - .65*scarce
        strength = sum(k[i]+k[4+j] for x,i,j in top)
        blocks.append((margin,risk,nr,nc,top,scarce,strength,cheap))
    return sorted(blocks,reverse=True)

def _access(block, k):
    # A deferred second split precludes using either of its beams.
    # Count high-scoring forecast cells incident to likely split lines.
    top, cheap = block[4], block[7]
    floor = top[-1][0]
    low = [(x,i,j) for x,i,j in cheap if x<=floor]
    if not low:
        return 0
    total = 0
    mass = 0
    for x, r, c in low:
        w = (1 if x>5 else .65) * (1 + (k[r]==2) + (k[c+4]==2))
        lines = set()
        for t,i,j in top:
            if i==r and j!=c and k[j+4]==4 and t>=9:
                lines.add(i)
            if j==c and i!=r and k[i]==4 and t>=9:
                lines.add(i)
        total += w*len(lines)
        mass += w
    return total/mass

def priority(key, scene):
    blocks = _features(scene)
    k = scene['k']
    margin,risk,nr,nc,top,scarce,strength,cheap = blocks[0]
    near = [(2.5**(b[0]-margin), b) for b in blocks if margin-b[0]<4.5]
    weights = sum(w for w,b in near)
    diversity = sum(w*sum(t not in top for t in b[4]) for w,b in near)/weights
    narrow = sum(w*(b[2]==3) for w,b in near)/weights
    both_cols = k[4:].count(2)==2
    if key == '1':
        # Ties between distinct groups of low-reliability beams make the
        # preferred coverage sensitive to the first-exposure heuristic.
        change = sum(w*sum(t not in cheap for t in b[-1])/len(b[-1]) for w,b in near)/weights
        return (2*change + .45*diversity + .75*narrow + .57*both_cols
                + .045*(strength-50) - .19*(margin-72) - .08*(len(cheap)-6))
    if key == '2':
        access = sum(w*_access(b,k) for w,b in near)/weights
        return (1.6*access + .49*(k[:4].count(2)==1) + .24*diversity
                - .21*(margin-72) + .09*(risk-4))
    # Close in adjusted value, different in reliability. Compare blocks
    # with similar numbers of beams to isolate the effect of shrinking k.
    tension = sum(w*abs(b[1]-risk)/(1+abs(b[2]+b[3]-nr-nc)) for w,b in near)/weights
    return (1.35*tension + .4*diversity + .65*narrow + .72*both_cols
            - .12*(margin-72) + .04*(strength-50))

