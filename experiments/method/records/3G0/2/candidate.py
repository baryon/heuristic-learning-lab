bonuses = {}
curves = {}

colors = {235:0, 64:1, 227:2}
values = {63:5, 85:7, 110:9, 165:10, 216:11}
heads = [150+150*r for r in range(4)] + [5+5*c for c in range(5)]
bits = [1 << i for i in range(9)]

# Distribution of bonus counts for a fixed set of shots: whenever the lit
# row is empty, use the most populous remaining row.
def bonus(rows):
    if rows in bonuses:
        return bonuses[rows]
    n = sum(rows)
    if not n:
        return (1.,)
    out = [0.]*(n+1)
    for j in range(4):
        more = int(rows[j] > 0)
        keep = list(rows)
        keep[j if more else 0] -= 1
        dist = bonus(tuple(sorted(keep,reverse=True)))
        for i,p in enumerate(dist):
            out[i+more] += p*.25
    bonuses[rows] = tuple(out)
    return bonuses[rows]

def miss_dist(mask):
    dist = [1.]
    for i in range(9):
        if mask & bits[i]:
            p = k[i] * .2
            nxt = [0.]*(len(dist)+1)
            for j,w in enumerate(dist):
                nxt[j] += w*p
                nxt[j+1] += w*(1-p)
            dist = nxt
    return tuple(dist)

def curve(rows, lost):
    # Estimate bonus points on successful shots under random losses.
    if (rows,lost) in curves:
        return curves[rows,lost]
    n = sum(rows)
    dist = bonus(rows)
    for j in range(lost):
        m = n-j
        dist = [(a*(m-i)+b*(i+1))/m for i,(a,b) in enumerate(zip(dist, dist[1:]))]
    mu = 2*sum(i*p for i,p in enumerate(dist))
    curves[rows,lost] = mu, [sum(dist[i:]) for i in range(len(dist)+1)]
    return curves[rows,lost]

def plan(known, free, steps, need1, need2, need3=None):
    # Compare submatrices. A new beam costs exactly one forecast if
    # it is first exposed together with an identified beam.
    best1 = best2 = best3 = -1
    for ext in extensions[known]:
        mask = known | ext
        rows = [0,0,0,0]
        total = count = 0
        for v,r,c,b in free:
            if b & mask == b:
                total += v
                rows[r] += 1
                count += 1
                if count == steps:
                    break
        if count < steps:
            continue
        shape = tuple(sorted(rows, reverse=True))
        dist = misses[ext]
        key = (shape, total, v, dist)
        pair = memo.get(key)
        if pair is None:
            pair = []
            cost = .6*total/steps + .4*v
            for lost, p in enumerate(dist):
                if lost > steps:
                    break
                mu, tail = curve(shape,lost)
                base = total - lost*cost
                exp = (base + mu)*.0015
                if lost >= steps:
                    base = exp = 0
                pair.append((p,base,tail,exp))
            memo[key] = pair
        u = w = z = 0.
        for p,base,tail,exp in pair:
            # Interpolate the survival function across adjacent thresholds.
            x = .5*(need1-base)
            if x <= 0:
                u += p*(1+exp)
            elif x >= len(tail)-1:
                u += p*exp
            else:
                j = int(x)
                u += p*(tail[j] + (x-j)*(tail[j+1]-tail[j])+exp)
            if need2 is not None:
                x = .5*(need2-base)
                if x <= 0:
                    w += p*(1+exp)
                elif x >= len(tail)-1:
                    w += p*exp
                else:
                    j = int(x)
                    w += p*(tail[j] + (x-j)*(tail[j+1]-tail[j])+exp)
            if need3 is not None:
                x = .5*(need3-base)
                if x <= 0:
                    z += p*(1+exp)
                elif x >= len(tail)-1:
                    z += p*exp
                else:
                    j = int(x)
                    z += p*(tail[j] + (x-j)*(tail[j+1]-tail[j])+exp)
        if u > best1:
            best1 = u
        if w > best2:
            best2 = w
        if z > best3:
            best3 = z
    return best1, best2, best3

def setup(green):
    global pred, k, misses, extensions
    pred = [colors[green[h]] for h in heads]
    k = [green[h+60:h+64].count(255) for h in heads]
    misses = {}
    extensions = {}
    for m in range(512):
        nr = (m&15).bit_count()
        nc = (m>>4).bit_count()
        if nr < 2 or nc < 2:
            continue
        out = []
        e = 511 ^ m
        while True:
            if ((m|e)&15).bit_count()*((m|e)>>4).bit_count() >= 10:
                out.append(e)
                if e not in misses:
                    misses[e] = miss_dist(e)
            if not e:
                break
            e = (e-1) & ~m
        extensions[m] = out

def next_turn(known, free, steps, need):
    # Score each affordable shot twice. A miss has the same value
    # whether or not that row is lit.
    lit = [0.] * 4
    plain = 0.
    for i,(v,r,c,b),p,m in options(known,free):
        rem = free[:i]+free[i+1:]
        hit,bright,fail = plan(m,rem,steps-1,need-v,need-v-2,need if p<1 else None)
        miss = (1-p)*fail
        q = p*(hit+.0015*v)+miss
        h = p*(bright+.0015*(v+2))+miss
        if q > plain:
            plain = q
        if h > lit[r]:
            lit[r] = h
    # The brightest choice in a row always dominates its plain value.
    return .25*sum(max(plain,x) for x in lit)

def opening(free):
    shortlist = []
    for i,a in enumerate(free):
        for b in free[i+1:]:
            if a[3] & b[3]:
                continue
            known = a[3] | b[3]
            rem = [e for e in free if e != a and e != b]
            val = plan(known, rem, 8, 70, None)[0]
            # Keep higher-value spare shots when plans are close.
            keep = .0002*(22-a[0]-b[0])
            shortlist.append((val+keep,keep,a,b,known,rem))
    best = -1.
    for _,keep,a,b,known,rem in sorted(shortlist,reverse=True)[:12]:
        val = next_turn(known, rem, 8, 70)+keep
        if val > best:
            best, pair = val, (a,b)
    return pair

def options(known, free, last=False):
    for i,e in enumerate(free):
        v,r,c,b = e
        extra = b & ~known
        if extra == b:
            if not last:
                continue
            p = (2*k[r]*k[c]+(5-k[r])*(5-k[c]))*.02
        else:
            p = k[extra.bit_length()-1]*.2 if extra else 1.
        yield i,e,p,known|b

def last_turn(known,free,need):
    # For each possible lit row, the last shot is a direct comparison.
    plain = 0.
    lit = [0.]*4
    for i,(v,r,c,b),p,m in options(known,free,True):
        q = p*((v>=need)-(0>=need)+.0015*v)
        h = p*((v+2>=need)-(0>=need)+.0015*(v+2))
        if q > plain:
            plain = q
        if h > lit[r]:
            lit[r] = h
    return (need<=0)+.25*sum(max(plain,x) for x in lit)

def two_turns(known,free,need):
    plain = 0.
    lit = [0.]*4
    for i,(v,r,c,b),p,m in options(known,free):
        rem = free[:i]+free[i+1:]
        failed = (1.-p)*last_turn(m,rem,need) if p < 1 else 0.
        q = failed + p*(last_turn(m,rem,need-v)+.0015*v)
        h = failed + p*(last_turn(m,rem,need-v-2)+.0015*(v+2))
        if q > plain:
            plain = q
        if h > lit[r]:
            lit[r] = h
    return .25*sum(max(plain,x) for x in lit)

def choose(known,free,need,hot,steps):
    best = -1.
    for i,e,p,m in options(known,free,steps==1):
        v,r,c,b = e
        payoff = v + 2*(hot==r)
        rem = free[:i]+free[i+1:]
        if steps == 1:
            hit,fail = payoff >= need, need <= 0
        elif steps <= 3:
            fn = last_turn if steps == 2 else two_turns
            hit = fn(m,rem,need-payoff)
            fail = fn(m,rem,need) if p < 1 else 0.
        else:
            # Revealed beams are the same after a hit or miss. Choose
            # the next shot anew after learning the score and lit row.
            hit = next_turn(m,rem,steps-1,need-payoff)
            fail = next_turn(m,rem,steps-1,need) if p < 1 else 0.
        val = p*(hit+.0015*payoff) + (1.-p)*fail
        if val > best:
            best, pick = val,e
    return pick

def decide(rgb):
    global memo, second
    green = rgb[1::3]
    turns = green[750:760].count(255)
    if turns == 1:
        _,r,c,_ = second
        return [0,r,c-4], 'Complete the selected four-beam opening.'
    memo = {}
    if turns == 0:
        setup(green)
    phase = [colors.get(green[h+2]) for h in heads]
    hot = next(r for r in range(4) if green[heads[r]+90] == 118)
    free, edges = [], []
    for r in range(4):
        for c in range(4,9):
            h = heads[r] + heads[c]
            if green[h+60] in colors:
                edges.append((r,c,colors[green[h+60]]))
            elif green[h+60] != 255:
                free.append((values[green[h]],r,c,bits[r]|bits[c]))
    free.sort(reverse=True)
    if not turns:
        first,second = opening(free)
        _,r,c,_ = first
        return [0,r,c-4], 'Rate both splits across all four possible lit rows.'
    for _ in edges:
        for r,c,t in edges:
            if phase[r] is not None:
                phase[c] = (t-phase[r])%3
            if phase[c] is not None:
                phase[r] = (t-phase[c])%3
    known = sum(bits[i] for i in range(9) if phase[i] is not None)
    score = green[768:778].count(255)*10 + green[828:838].count(255)
    v,r,c,b = choose(known,free,78-score,hot,10-turns)
    guess = sum(pred[i] if phase[i] is None else phase[i] for i in (r,c))%3
    text = 'Lock in a known sum.' if b&known==b else 'Use forecast to reveal a new phase.'
    return [1,r,c-4,guess], text
