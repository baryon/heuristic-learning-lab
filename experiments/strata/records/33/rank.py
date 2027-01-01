def _ramp(x):
    # Smooth cdf for the bonus, allowing for uncertain row availability.
    if x >= 6:
        return 1.
    if x <= -6:
        return 0.
    return .5 + x*(.125 - x*x/864)

def _rectangles(v):
    # Summarise the available value in rectangles after a pair of
    # disjoint sacrifices. Retain the cheaper diagonal in each 2x2.
    anchors = []
    for r in range(4):
        for s in range(r):
            for c in range(5):
                for d in range(c):
                    diag = ((r,c),(s,d))
                    alt = ((r,d),(s,c))
                    a,b = min((diag,alt), key=lambda ab:sum(v[i][j] for i,j in ab))
                    mask = (1<<r)|(1<<s)|(16<<c)|(16<<d)
                    anchors.append((mask,a,b))
    for mask in range(512):
        if (mask & 15).bit_count()*(mask>>4).bit_count()<10:
            continue
        edges = sorted(((v[i][j],(i,j)) for i in range(4) if mask&(1<<i)
                           for j in range(5) if mask&(16<<j)),reverse=True)[:10]
        for m,a,b in anchors:
            if m & mask != m:
                continue
            cells = [(x,ij[0]) for x,ij in edges if ij!=a and ij!=b][:8]
            total = sum(x for x,i in cells)
            if total<70:
                continue
            # Proxy for how evenly eight exposures can cover the rows.
            count = [0]*4
            for x,i in cells:
                count[i]+=1
            light = 6.2 + 1.5*sum(n>0 for n in count)-.13*(sum(n*n for n in count)-16)
            yield m,mask^m,total,light,cells[-1][0]

def _sensitivity(v,k):
    summary = {}
    probs = {}
    for m,e,t,light,low in _rectangles(v):
        if e not in probs:
            p = [1.,0.,0.,0.]
            expected = 0
            for i in range(9):
                if e & (1<<i):
                    hit = k[i]*.2
                    expected += 1-hit
                    for j in (3,2,1):
                        p[j] = hit*p[j] + (1-hit)*p[j-1]
                    p[0]*=hit
            probs[e] = p,expected
        (p0,p1,p2,p3),miss = probs[e]
        # Approximate the mass around the one-, two- and three-error
        # boundaries. Sensitivity is measured across cost assumptions.
        effective = t+light
        delta = (t/8-low)
        z = summary.setdefault(m,[0.,0.])
        for j,u in enumerate((0.,.4*delta)):
            score = p0+p1*_ramp(.875*effective+u-70.)
            score += p2*_ramp(.75*effective+2*u-70.)
            score += p3*_ramp(.625*effective+3*u-70.)
            score += .0015*(effective*(1-miss/8)+u*miss)
            if score>z[j]:
                z[j]=score
    if not summary:
        return 0., 0., 0.
    a,b = zip(*summary.values())
    x,y = max(a),max(b)
    def weights(seq,hi,temp):
        v = [(1+((hi-i)/temp)**2)**-2 for i in seq]
        total=sum(v)
        return [i/total for i in v]
    diff = 0
    for temp in (.0015,.006,.016):
        l = weights(a,x,temp)
        r = weights(b,y,temp)
        diff += sum(abs(i-j) for i,j in zip(l,r))/6
    return diff, 1.12-x, y-x

def priority(key,scene):
    v,k = scene['values'],scene['k']
    if key=='1':
        # Nearby alternative probe values on a common beam.
        # Reliable beams are more likely to be left for forecasting.
        score = 0.
        for beam,row in enumerate(v+list(zip(*v))):
            cross = k[4:] if beam<4 else k[:4]
            for i,x in enumerate(row):
                for j,y in enumerate(row):
                    if 7<=x<y<=x+2:
                        score += ((k[beam]-1)*(6-cross[i])*(6-cross[j])
                                  *(x-5)/(y-x+1))
        return score
    d,weak,shift = _sensitivity(v,k)
    return d+2*(weak+shift)
