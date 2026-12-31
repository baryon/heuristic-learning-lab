"""Independent cabinet oracle for T20. Cap zero denotes no saturation."""
from random import Random

TOOLS = "01234"
FAMILY = (1,2,3,4,5,0)
MAIN = (3,4,5,0)
DEVICES = (2,)+MAIN
N = 16
ORDERS = 512
HORIZONS = (8,10,12)
BUDGETS = (8,10,12,16)
LIMITS = (8,12)


def read(t,cap):
    hits = [0]*5
    last = [-1]*5
    p = list(range(5))
    out = []
    for j,x in enumerate(map(int,t)):
        out.append(str(p.index(x)))
        last[x] = j
        hits[x] = min(cap or 12,hits[x]+1)
        p.sort(key=lambda z:(-hits[z],-last[z],z))
    return "".join(out)


def equivalent(c,h):
    # First possible difference from any larger cap requires 2c+2 reads.
    return c if c and 2*c+2<=h else 0


def classes(live,h):
    return {equivalent(c,h) for c in live}


def possible(live,h,width):
    return len(classes(live,min(h,width)))==len(classes(live,h))


def draw(rng,n,k):
    return ["".join(rng.choices(TOOLS,k=k)) for _ in range(n)]


def labs(seed):
    rng = Random(seed)
    groups = []
    tries = 0
    while len(groups)<N:
        tries += 1
        tapes = draw(rng,24,8)
        data = {c:tuple((t,read(t,c)) for t in tapes) for c in FAMILY}
        if len({data[c] for c in (1,2,3)})==3 and len({data[c] for c in MAIN})==1:
            groups.append(data)
    return groups,tries


def stress(c,h):
    return [a*(c+1)+b*c+a*(h-2*c-1) for a in TOOLS for b in TOOLS if a!=b]


def orders(seed):
    rng = Random(seed)
    return {h:{"random":draw(rng,ORDERS,h),
               **{str(c):stress(c,h) for c in (3,4,5) if 2*c+2<=h}} for h in HORIZONS}
