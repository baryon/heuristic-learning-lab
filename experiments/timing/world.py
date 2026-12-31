"""Hidden T5 stream generator. K is known to developers. N is withheld."""
import random

KINDS = ("stable","known","new","return")
MODES = ("auto","yoked","fixed","none")
STEPS = 96
LIMIT = 4
PAIRS = 160


def setting(kind, t, first, end):
    if t < first or kind=="stable" or (kind=="return" and t>=end):
        return "base"
    return "N" if kind=="new" else "K"


def outlet(x, state):
    a,b,c,d=x
    mod = (state=="K" and a>=2 and c%2==1) or (state=="N" and b%2==1 and c>=2)
    return (a+c+2*(b>=2)+2*mod)%4


def source(seed):
    rng = random.Random(seed)
    first = rng.randint(17,55)
    end = first + rng.randint(12,28)
    orders = []
    for _ in range(STEPS):
        a,b,c = (rng.randrange(4) for _ in range(3))
        error = rng.randint(1,3) if rng.randrange(32)==0 else 0
        orders.append(((a,b,c,c),error,rng.randrange(8)==0))
    return first,end,orders


def inputs(seed,kind,dense):
    first,end,orders = source(seed)
    for t,(x,error,seen) in enumerate(orders,1):
        state = setting(kind,t,first,end)
        y = (outlet(x,state)+error)%4
        yield x,y,dense or seen,state
