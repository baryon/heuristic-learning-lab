"""The T23 stream generator. The score uses post-observation states."""
from functools import lru_cache
from random import Random

TOOLS = "01234"
STATES = ("",*TOOLS)
KINDS = ("stable","persist","return","brief","again")
N = 80
DAYS = 120
BUDGET = 10


def streams(seed):
    rng = Random(seed)
    orders = tuple("".join(rng.choices(TOOLS,k=12)) for _ in range(DAYS))
    t = rng.randint(16,60)
    a = rng.choice(TOOLS)
    r = rng.randint(16,30)
    end = r+rng.randint(18,26)
    b = rng.choice(TOOLS.replace(a,""))
    events = {"stable":[],"persist":[(t,DAYS+1,a)],
              "return":[(t,t+rng.randint(24,42),a)],"brief":[(t,t+rng.randint(5,12),a)],
              "again":[(r,end,a),(end+rng.randint(16,24),DAYS+1,b)]}
    return orders,events


def truth(events,day):
    return next((a for start,end,a in events if start<=day<end),"")


@lru_cache(150000)
def read(tape,tool):
    scores = [0]*5
    box = list(TOOLS)
    slots = ""
    for x in tape:
        pos = box.index(x)
        slots += str(pos)
        scores[int(x)] = min(scores[int(x)]+1,5 if x==tool else 12)
        box.insert(0,box.pop(pos))
        box.sort(key=lambda a:scores[int(a)],reverse=True)
    return slots


def probe(x):
    return x*2+(TOOLS[(int(x)+1)%5]+x)*5


def fixed(day):
    if (day-6)%12:
        return ""
    return probe(TOOLS[((day-6)//12)%5])


def on_error(current,tape,y):
    if read(tape,current)==y:
        return current
    return next(x for x in STATES if read(tape,x)==y)
