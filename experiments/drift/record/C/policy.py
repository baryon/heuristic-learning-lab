"""Selective binary feedback for contextual tool inspections."""
from math import exp, log, sqrt

_TOOLS = '01234'
# Support for a probability of detecting a defect, conditional on ONE test.
_OLD = (.003, .02, .05, .085, .13, .20, .30, .45, .65, .86)
_RECUR = (.23, .25, .16, .11, .08, .065, .05, .03, .017, .008)
_NEW = (.005, .035, .07, .11, .15, .20, .29, .48, .73)
_ELSE = (.03, .105, .21, .29, .22, .105, .024, .012, .004)
# (number of contexts, initial probability of this partition)
_A = ((1,.42),(2,.40),(5,.11),(10,.07))
_B = ((1,.43),(2,.21),(5,.08),(4,.08),(10,.06),(8,.05),
      (5,.03),(20,.04),(10,.02))


def start(n):
    def groups(spec):
        return [[0.0]+[0]*size for size,_ in spec]
    return [n, groups(_A), groups(_B), [0,0], [0]*40]


def _contexts(b, x, y):
    if y==x:
        return (0, b, x, b*5+x)
    r = (y-x)%5-1
    return (0, b, y, r, b*5+y, b*4+r, x, 4*x+r, 5*b+x)


def _pack(i, probabilities):
    # Store each posterior mass to 12 bits, and a 10-bit observation time.
    code = 0
    for v in reversed(probabilities):
        code = (code<<12) | round(4095*v)
    return str((code<<10) | i)


def _prior(code, i, base, hazard):
    if not code:
        return base
    code = int(code)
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
    for g,index,share in zip(groups,indices,mix):
        code = g[1+index]
        moments = cache.get(code)
        if moments is None:
            a = b = 0.
            for p,w in zip(grid,_prior(code,i,base,hazard)):
                term = w*p
                a += term
                b += term*p
            cache[code] = moments = (a,b)
        mean += share*moments[0]
        second += share*moments[1]
    return mean, sqrt(max(0.,second-mean*mean))


def _learn(groups, indices, recur, i, hit):
    _,grid,base,hazard = _params(recur)
    result = []
    for g,index in zip(groups,indices):
        dist = _prior(g[index+1],i,base,hazard)
        post = [w*(p if hit else 1-p) for w,p in zip(dist,grid)]
        evidence = sum(post)
        # Discount predictive log likelihood so obsolete partitions can yield.
        cell = g[:]
        cell[0] = round(.992*g[0]+log(evidence), 6)
        cell[index+1] = _pack(i,[v/evidence for v in post])
        result.append(cell)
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
    if obs is None: return memory
    n,a,c,ages,uses = memory
    x,b = int(old), int(mark=='B')
    y,hit = obs
    indices = _contexts(b,x,y)
    ages = ages[:]
    if x==y:
        a = _learn(a,indices,True,i,hit)
        ages[b] = 0
    else:
        c = _learn(c,indices,False,i,hit)
        ages[b] += 1
        uses = uses[:]
        uses[_index(b,x,y)] += 1
    return [n,a,c,ages,uses]


def _probe(y):
    return _TOOLS[y]*6+_TOOLS[(y+1)%5]*5+_TOOLS[y]


def choose(memory, i, old, mark):
    n,a,c,ages,uses = memory
    x,b = int(old), int(mark=='B')
    left = n-i
    future = min(1.,sqrt(left/45))
    po,so = _forecast(a,_mixture(a,True),_contexts(b,x,x),True,i,{})
    weights = _mixture(c,False)
    cache = {}
    alternatives = []
    for y in range(5):
        if y==x: continue
        p,s = _forecast(c,weights,_contexts(b,x,y),False,i,cache)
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
    due = ages[b]>=deadline and left>=10
    curiosity = .86*so + .0095*min(5,ages[b])
    if due or po+future*curiosity>merit(best):
        target = x
    return _TOOLS[usual],_probe(target)
