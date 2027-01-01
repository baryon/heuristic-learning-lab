"""One censored Bernoulli observation per device, with changing contexts."""
from math import exp, log, sqrt

def _probe(a):
    return str(a)*6 + str((a+1)%5)*5 + str(a)


def _decode(tape, slots):
    # Only a 6:5 split with the five most recent can invert an order.
    if len(tape)!=12 or len(slots)!=12:
        return None
    y = tape[-2]
    other = tape[:-1].replace(y,'')
    if len(other)!=6 or other!=other[0]*6:
        return None
    x = other[0]
    if tape[-1] not in (x,y):
        return None
    return int(x), int(slots[-1]!=('0' if tape[-1]==x else '1'))


# States of a filter. q is the chance of relapse, r the chance for each
# other tool, and 1-q-4*r the normal mass. Filter restarts allow drift.
_GRID = tuple((q,(1-q)*f/4,u*v)
              for q,u in ((.004,.36),(.04,.21),(.12,.16),(.23,.11),
                          (.4,.075),(.64,.055),(.88,.03))
              for f,v in ((.22,.12),(.64,.36),(.95,.52)))
_PRIOR = tuple(w for q,r,w in _GRID)
_SCALE = 10**7

# Other models use Bernoulli marginals for several ways of sharing evidence.
# The first two experts below refer to the pooled and by-mark grid filters.
_BASE = (.212,.246, .107,.107,.042,.041,.029,.03,.03,.027,.026,.025,.02,.018,.017,.012,.011)
_SIZE = (2,4,5,6,5,10,12,10,6,8,50)


def _keys(o,m,a):
    other = int(a!=o)
    delta = (a-o)%5
    identity = 1+a if other else 0
    return (other,2*m+other,delta,identity,a,5*m+delta,6*m+identity,
            5*m+a,o if not other else 5,
            (o%2)+2*other+4*m,25*m+5*o+a)


# Extra filters allow the frequently failing item to change. A state
# specifies the hot tool (absolute or relative to the old one) and rates.
_HOT = tuple((a,p,r) for a in range(5)
             for p,r in ((.34,.11),(.55,.06),(.8,.025)))


def start(n):
    filters = [[round(_SCALE*v) for v in _PRIOR] for _ in range(3)]
    filters.extend([[1]*len(_HOT) for _ in range(6)])
    return [n, [0.]*len(_BASE), filters, [[0]*k for k in _SIZE]]


def _mix(scores):
    # Power-likelihood weighting with a small fixed share for changes.
    peak = max(scores)
    u = [b*exp(.82*(a-peak)) for a,b in zip(scores,_BASE)]
    total = sum(u)
    return [.985*w/total+.015*b for w,b in zip(u,_BASE)]


def _filter(prev, h):
    total = sum(prev)
    return [p*(1-h)/total+h*w for p,w in zip(prev,_PRIOR)]


def _stats(k,row,i,repeat):
    # One integer packs effective sample mass, hits and last observation.
    # Decay limits each mass to <144 even if seen on every device.
    z,t = divmod(row,1024)
    n,s = divmod(z,200000)
    decay = (.991 if k<2 else .993)**(i-t)/1000
    # The identity-only experts don't see whether a tool is the old one.
    if k in (4,7):
        a,b = .82,5.2
    elif repeat:
        a,b = .56,4.4
    elif k<2 or k in (8,9):
        a,b = 2.1,12.5
    else:
        a,b = .84,5.5
    n = n*decay
    s = s*decay
    count = b+n
    p = (a+s)/count
    return p,p*p+p*(1-p)/(count+1),n,s


def _moments(weights):
    q = r = qq = rr = 0.
    for w,(x,y,_) in zip(weights,_GRID):
        q += w*x
        r += w*y
        qq += w*x*x
        rr += w*y*y
    return ((r,rr),(q,qq))


def _additional(filters,m):
    for ix in (3,4,5+2*m,6+2*m):
        row = filters[ix]
        hazard = .011 if ix<5 else .017
        z = (1-hazard)/sum(row)
        base = hazard/len(row)
        yield ix,[z*x+base for x in row]


def _estimates(memory,i,o,m):
    _,scores,filters,counts = memory
    weights = _mix(scores)
    pooled = _moments(_filter(filters[0],.007))
    local = _moments(_filter(filters[m+1],.012))
    extra = [0.]*5
    second = [0.]*5
    for (ix,ws),v in zip(_additional(filters,m),weights[-4:]):
        r0 = r2 = 0.
        for (d,p,r),w in zip(_HOT,ws):
            a = (d+o)%5 if ix%2 else d
            r0 += w*r
            r2 += w*r*r
            extra[a] += v*w*(p-r)
            second[a] += v*w*(p*p-r*r)
        for a in range(5):
            extra[a] += v*r0
            second[a] += v*r2
    values = []
    for a in range(5):
        repeat = (a==o)
        x,y = pooled[repeat]
        u,v = local[repeat]
        mean = weights[0]*x + weights[1]*u
        moment = weights[0]*y + weights[1]*v
        for j,key in enumerate(_keys(o,m,a)):
            p,p2,n,s = _stats(j,counts[j][key],i,repeat)
            mean += weights[j+2]*p
            moment += weights[j+2]*p2
        mean += extra[a]
        moment += second[a]
        values.append((mean,sqrt(max(0.,moment-mean*mean))))
    return values


def choose(memory,i,old,mark):
    n,_,_,counts = memory
    o = int(old)
    m = int(mark=='B')
    vals = _estimates(memory,i,o,m)
    # Tie-breaking varies across devices, but never imports extra state.
    order = tuple((o+i+k)%5 for k in range(5))
    best = max(order,key=lambda a:vals[a][0])
    if i>=n:
        return str(best),_probe(best)
    future = min(1.,sqrt((n-i)/56))
    def index(a):
        p,s = vals[a]
        if a==o:
            age = i-counts[1][2*m]%1024
            bonus = .0037*min(age,45)
        else:
            age = i-counts[1][2*m+1]%1024
            bonus = .003*min(age,50)
            bonus += .00032*min(i-counts[5][5*m+(a-o)%5]%1024,60)
            bonus += .00022*min(i-counts[7][5*m+a]%1024,60)
        return p+future*(.49*s+bonus)
    actual = max(order,key=index)
    return str(best),_probe(actual)


def update(memory,i,old,mark,tape,slots):
    event = _decode(tape,slots)
    if event is None:
        return memory
    a,hit = event
    n,scores,filters,counts = memory
    o = int(old)
    m = int(mark=='B')
    repeat = a==o
    posterior = list(filters)
    likelihoods = []
    for r,h in ((0,.007),(m+1,.012)):
        prior = _filter(filters[r],h)
        raw = []
        for w,g in zip(prior,_GRID):
            p = g[0 if repeat else 1]
            raw.append(w*(p if hit else 1-p))
        z = sum(raw)
        likelihoods.append(z)
        posterior[r] = [round(w*_SCALE/z) for w in raw]
    tables = []
    for j,key in enumerate(_keys(o,m,a)):
        row = counts[j]
        p,_,mass,yes = _stats(j,row[key],i,repeat)
        likelihoods.append(p if hit else 1-p)
        nxt = list(row)
        nxt[key] = (round(1000*(mass+1))*200000+round(1000*(yes+hit)))*1024+i
        tables.append(nxt)
    for ix,ws in _additional(filters,m):
        d = (a-o)%5 if ix%2 else a
        raw = []
        for (x,p,r),w in zip(_HOT,ws):
            t = p if x==d else r
            raw.append(w*(t if hit else 1-t))
        z = sum(raw)
        posterior[ix] = [round(w*_SCALE/z) for w in raw]
        likelihoods.append(z)
    score = [.989*prev+log(lik) for prev,lik in zip(scores,likelihoods)]
    peak = max(score)
    return [n,[round(s-peak,7) for s in score],posterior,tables]
