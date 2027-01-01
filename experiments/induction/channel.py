# Only the host sees the mechanism. Seeds select devices and independent sampling streams.
import random as _random
from functools import lru_cache as _cache


@_cache(None)
def population():
    return tuple(tuple(row) for _,row in laws())


def samples(rng,mode):
    left = list(range(49))
    history = []
    for _ in range(9):
        def weight(j):
            a,b = abs(j//7-3),abs(j%7-3)
            return int(max(a,b)<=1) if mode=="stress" else (4-a)*(4-b)
        k = rng.choices(left,weights=list(map(weight,left)))[0]
        history.append(k)
        left.remove(k)
    return history


def optimal(table,goals):
    return [min(range(7),key=lambda y:abs(table[x*7+y]-goals[x])) for x in range(7)]


def hits(table,goals,controls):
    return sum(abs(table[7*x+v]-goals[x])==abs(table[7*x+w]-goals[x])
               for x,(v,w) in enumerate(zip(controls,optimal(table,goals))))


class Bench:
    def __init__(self,seed,mode):
        if mode not in ("standard","stress"):
            raise ValueError(mode)
        rng = _random.Random(seed)
        self.table = population()[rng.randrange(len(population()))]
        self.mode = mode
        self.goals = [rng.randrange(10) for _ in range(7)]
        self.stream = samples(rng,mode)
        self.exposed = self.stream[:2]
        self.uniform = self.exposed+rng.sample([k for k in range(49) if k not in self.exposed],7)
        self.score,self.status,self.role = 0,"playing",None
        self.track = []

    @property
    def case_id(self):
        # True device identity, even different target orders cannot restore an excluded unit.
        return bytes(self.table).hex()

    def image(self):
        buf = bytearray()
        for x in range(7):
            for j in range(7*x,7*x+7):
                buf.extend((40+20*self.table[j],190,156) if j in self.exposed else (20,35,55))
            buf.extend((40+20*self.goals[x],158,230))
            buf.extend((255,190,104) if self.mode=="stress" else (186,214,255))
        return bytes(buf)

    def step(self,action):
        if self.status!="playing" or type(action)!=list or len(action)!=3:
            raise ValueError("action")
        p,model,settings = action
        if type(p)!=int or type(model)!=list or type(settings)!=list or len(model)!=49 or len(settings)!=7:
            raise ValueError("format")
        if not all(type(v)==int and 0<=v<=9 for v in model) or not all(type(v)==int and 0<=v<7 for v in settings):
            raise ValueError("range")
        n = len(self.exposed)
        if n==9:
            if p!=-3:
                raise ValueError("terminal action")
            count = hits(self.table,self.goals,settings)
            self.score = count*100//7
            self.status = "won" if count>=6 else "lost"
            self.track.append(action)
            return
        role = "B" if p==-1 else "C" if p==-2 else "A"
        if self.role not in (None,role):
            raise ValueError("changed sampling rule")
        j = self.stream[n] if role=="B" else self.uniform[n] if role=="C" else p
        if j in self.exposed or not 0<=j<49:
            raise ValueError("probe")
        self.role = role
        self.track.append(action)
        self.exposed.append(j)


def make(seed,variant):
    return Bench(seed,variant)
