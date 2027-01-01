"""Selective binary feedback for contextual tool inspections."""
from math import exp, log, sqrt

_TOOLS = '01234'
# Support for a probability of detecting a defect, conditional on ONE test.
_OLD = (.003, .02, .05, .085, .13, .20, .30, .45, .65, .86)
_RECUR = (.23, .25, .16, .11, .08, .065, .05, .03, .017, .008)
_NEW = (.005, .035, .07, .11, .15, .20, .29, .48, .73)
_ELSE = (.03, .105, .21, .29, .22, .105, .024, .012, .004)
# (number of contexts, initial probability of this partition)
_A = ((1,.26),(2,.24),(5,.07),(10,.04),(2,.25),(2,.10),(4,.04))
# One candidate treats recurrence differently after a repeated vs changed
# mark. Its competitors include uninformative priors and no dependence at all.
_TRANSFER = (
    (.38,.33,.15,.065,.036,.02,.010,.006,.002,.001),
    (.006,.008,.012,.018,.032,.085,.18,.42,.20,.039)
)
_B = ((1,.37),(2,.18),(5,.08),(4,.08),(10,.06),(8,.05),
      (5,.03),(20,.04),(10,.02),(2,.09))


def start(n):
    def groups(spec):
        return [[0.0]+[0]*size for size,_ in spec]
    return [n, groups(_A), groups(_B), [0]*4, [0]*40, -1]


def _contexts(b, x, y, prev):
    match = int(prev==b) if prev>=0 else -1
    if y==x:
        return (0, b, x, b*5+x, match, match, prev*2+b)
    r = (y-x)%5-1
    return (0, b, y, r, b*5+y, b*4+r, x, 4*x+r, 5*b+x, match)


def _pack(i, probabilities):
    # Store each posterior mass to 12 bits, and a 10-bit observation time.
    code = 0
    for v in reversed(probabilities):
        code = (code<<12) | round(4095*v)
    return format((code<<10) | i, "x")


def _prior(code, i, base, hazard):
    if not code:
        return base
    code = int(code,16)
    keep = (1-hazard)**(i-(code&1023))
    code >>= 10
    weights = []
    for _ in base:
        weights.append(code&4095)
        code >>= 12
    scale = keep/sum(weights)
    return [x*scale+(1-keep)*p for x,p in zip(weights,base)]


def _params(recur):
    if recur: return _A,_OLD,_RECUR,.0055
    return _B,_NEW,_ELSE,.003


def _mixture(groups, recur):
    spec,_,_,_ = _params(recur)
    top = max(g[0] for g in groups)
    values = [p*exp(.90*(g[0]-top)) for g,(_,p) in zip(groups,spec)]
    total = sum(values)
    return [v/total for v in values]


def _forecast(groups, mix, indices, recur, i, cache):
    _,grid,base,hazard = _params(recur)
    mean = second = 0.
    for j,(g,index,share) in enumerate(zip(groups,indices,mix)):
        directional = recur and j==4 and index>=0
        prior = _TRANSFER[index] if directional else base
        code = g[1+index] if index>=0 else 0
        key = (code,directional)
        moments = cache.get(key)
        if moments is None:
            a = b = 0.
            for p,w in zip(grid,_prior(code,i,prior,hazard)):
                term = w*p
                a += term
                b += term*p
            cache[key] = moments = (a,b)
        mean += share*moments[0]
        second += share*moments[1]
    return mean, sqrt(max(0.,second-mean*mean))


def _learn(groups, indices, recur, i, hit):
    _,grid,base,hazard = _params(recur)
    result = []
    for j,(g,index) in enumerate(zip(groups,indices)):
        if index<0:
            # First device has no adjacent mark. Give the transition
            # experts the same score as the generic prior, and no sample.
            result.append([result[0][0]]+g[1:])
            continue
        prior = _TRANSFER[index] if recur and j==4 else base
        dist = _prior(g[index+1],i,prior,hazard)
        post = [w*(p if hit else 1-p) for w,p in zip(dist,grid)]
        evidence = sum(post)
        # Discount predictive log likelihood so obsolete partitions can yield.
        cell = g[:]
        cell[0] = round(.992*g[0]+log(evidence), 6)
        cell[index+1] = _pack(i,[v/evidence for v in post])
        result.append(cell)
    # Bound the memory of a previously dominant model after a regime change.
    floor = max(g[0] for g in result) - 8.
    for g in result:
        g[0] = max(floor,g[0])
    return result


def _evidence(tape, slots):
    # Among the first eleven, the six-use tool must lose a tie at the
    # cap. The twelfth read may be EITHER of the two tools.
    if len(tape)!=12 or len(slots)!=12:
        return None
    other = tape[10]
    if tape.count(other,0,11)!=5: return None
    focus = next(c for c in tape[:11] if c!=other)
    if tape.count(focus,0,11)!=6 or tape[-1] not in (focus,other):
        return None
    return int(focus), slots[-1]==('1' if tape[-1]==focus else '0')


def _index(b,x,y):
    return (5*b+x)*4+(y-x)%5-1


def update(memory, i, old, mark, tape, slots):
    obs = _evidence(tape,slots)
    n,a,c,ages,uses,prev = memory
    x,b = int(old), int(mark=='B')
    if obs is None: return [n,a,c,ages,uses,b]
    y,hit = obs
    indices = _contexts(b,x,y,prev)
    ages = ages[:]
    if x==y:
        a = _learn(a,indices,True,i,hit)
        ages[b] = 0
        if prev>=0: ages[2+int(b==prev)] = 0
    else:
        c = _learn(c,indices,False,i,hit)
        ages[b] += 1
        if prev>=0: ages[2+int(b==prev)] += 1
        uses = uses[:]
        uses[_index(b,x,y)] += 1
    return [n,a,c,ages,uses,b]


def _probe(y):
    return _TOOLS[y]*6+_TOOLS[(y+1)%5]*5+_TOOLS[y]


def choose(memory, i, old, mark):
    n,a,c,ages,uses,prev = memory
    x,b = int(old), int(mark=='B')
    left = n-i
    future = min(1.,sqrt(left/45))
    rec = _mixture(a,True)
    po,so = _forecast(a,rec,_contexts(b,x,x,prev),True,i,{})
    weights = _mixture(c,False)
    cache = {}
    alternatives = []
    for y in range(5):
        if y==x: continue
        p,s = _forecast(c,weights,_contexts(b,x,y,prev),False,i,cache)
        u = uses[_index(b,x,y)]
        # Spread low-cost exploration over labels and cyclic offsets.
        alternatives.append((p,s,u,y))
    p,s,_,y = max(alternatives,key=lambda v:(v[0],-v[2],-v[3]))
    usual = x if po>p else y
    if not left: return _TOOLS[usual],_probe(usual)

    def merit(v):
        return v[0]+future*(.58*v[1]+.024/sqrt(1+v[2]))
    best = max(alternatives,key=merit)
    target = best[3]
    # As evidence for a low recurrence rate accumulates, space out checks.
    # Still revisit each mark in case its behaviour has changed.
    gap = max(0.,p-po)
    deadline = min(24,4+round(65*gap))
    # Audit the grouping which currently matters. Otherwise observations
    # from the repeated-mark group can starve the changed-mark group.
    depth = sum(rec[4:])
    stale = ages[2+int(prev==b)]
    due = (ages[b]>=deadline or (depth>.2 and stale>=deadline)) and left>=10
    curiosity = .86*so + .0095*min(5,ages[b])
    if due or po+future*curiosity>merit(best):
        target = x
    return _TOOLS[usual],_probe(target)
