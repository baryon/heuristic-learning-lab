"""Per-tool saturation stress test. Settings are encoded as sets of capped tools."""
from functools import cache
from itertools import combinations,product
from math import comb

TOOLS = "01234"
ALL = TOOLS
NONE = ""
SETTINGS = (NONE,ALL,*TOOLS)
BUDGETS = (16,24,36,48,60)
POLICIES = ("repeat","random","rotate")
PROBE = "001010101010"
FOCUS = tuple(a*6+b*5+a for a in TOOLS for b in TOOLS if a!=b)


@cache
def read(t,setting):
    count = dict.fromkeys(TOOLS,0)
    box = list(TOOLS)
    ans = ""
    for x in t:
        i = box.index(x)
        ans += str(i)
        count[x] += 1
        if x in setting and count[x]>5:
            count[x] = 5
        box.insert(0,box.pop(i))
        box.sort(key=count.get,reverse=True)
    return ans


def probe(x):
    return PROBE.translate(str.maketrans("01",x+TOOLS[(int(x)+1)%5]))


def schedules(policy,n):
    if policy=="random":
        return ("0"+"".join(s) for s in product(TOOLS,repeat=n-1))
    if policy=="repeat":
        return ("0"*n,)
    if policy=="rotate":
        return (TOOLS[:n],)
    raise ValueError(policy)


def update(live,t,y):
    return tuple(s for s in live if read(t,s)==y)


def compare(tapes,actual,pred):
    return [read(t,actual)==read(t,pred) for t in tapes]


def critical(x):
    # To see saturation at all, two tools must have been used six and five times.
    # Enumerate either possible last read, including prefixes with no distinction.
    for y in TOOLS:
        if x==y:
            continue
        for idx in combinations(range(11),6):
            prefix = "".join(x if j in idx else y for j in range(11))
            yield prefix+x
            yield prefix+y


PER_TOOL = 4*comb(10,6)*2


def census():
    result = {}
    for x in TOOLS:
        n = hits = 0
        for t in critical(x):
            n += 1
            a,b = read(t,NONE),read(t,ALL)
            hits += a!=b
            for setting in TOOLS:
                if read(t,setting)!=(b if setting==x else a):
                    raise ValueError((t,setting))
        if hits!=PER_TOOL:
            raise ValueError(x)
        result[x] = [n,hits]
        read.cache_clear()
    return result


def errors(actual,pred):
    return len(set(actual)^set(pred))*PER_TOOL
