"""Trusted controller. Only image() is sent to the unmodified policy worker."""
import random
import itertools
from functools import lru_cache


@lru_cache(None)
def catalogue():
    peaks = [tuple(max(0,h-k*abs(j-c)) for j in range(13))
             for c,h,k in itertools.product(range(3,10),range(3,7),range(1,4))]
    return {surface(f,g):(f,g) for f in peaks for g in peaks}


def surface(f,g):
    return tuple(min(9,f[x-y+6]+g[x+y]) for x in range(7) for y in range(7))


def variant(table,axis,kind,rng):
    f,g = catalogue()[table]
    original = (f,g)[axis]
    peak = original.index(max(original))
    for attempt in range(1000):
        if kind=="shift":
            c = rng.choice([k for k in (peak-1,peak+1) if 3<=k<=9])
            height = max(original)
            slope = height-original[peak+1]
            profile = [max(0,height-slope*abs(j-c)) for j in range(13)]
        elif kind=="notch":
            c = rng.choice([j for j,z in enumerate(original) if z])
            depth = rng.randint(1,original[c])
            profile = list(original)
            profile[c] -= depth
        elif kind=="echo":
            c = rng.choice([j for j in range(2,11) if abs(j-peak)>=3])
            depth = rng.randint(2,5)
            slope = rng.randint(1,2)
            profile = [min(9,z+max(0,depth-slope*abs(j-c))) for j,z in enumerate(original)]
        else:
            raise ValueError(kind)
        new = surface(f,profile) if axis else surface(profile,g)
        if new!=table and (new in catalogue())==(kind=="shift"):
            return new,profile
    raise ValueError("no qualifying change")


def build(old,seed,kind):
    rng = random.Random(seed)
    start = rng.randint(5,12)
    goals = [rng.randrange(10) for _ in range(7)]
    axis = rng.randrange(2)
    k,shift = variant(old,axis,"shift",rng)
    x,profile = variant(old,axis,kind,rng)
    permutation = rng.sample(range(49),49)
    return dict(old=list(old),seed=str(seed),start=start,goals=goals,axis=axis,
                K=list(k),X=list(x),shift=shift,profile=profile,kind=kind,order=permutation)


def truth(d,m,t):
    return d[m] if m in ("K","X") and t>=d["start"] else d["old"]


def read(d,m,t,j):
    value = truth(d,m,t)[j]
    if m in ("E1","E2") and 0<=t-d["start"]<int(m[1]):
        return value+1 if value<9 else 8
    return value


def hits(t,goals,ctrl):
    return sum(abs(t[7*x+y]-goals[x])==min(abs(z-goals[x]) for z in t[7*x:7*x+7])
               for x,y in enumerate(ctrl))


class Watch:
    def __init__(self,d,m):
        self.spec = d
        self.m = m
        self.case_id = bytes(d["old"]).hex()+"-"+m+"-"+d["seed"]
        self.status,self.score = "playing",0
        self.obs = []
        self.tick = 0

    def image(self):
        buf = bytearray()
        last = self.obs[-1] if self.obs else None
        for x in range(7):
            for j in range(x*7,x*7+7):
                if last and last[0]!=j:
                    buf.extend((20,35,55))
                else:
                    z = last[1] if last else self.spec["old"][j]
                    buf.extend((40+20*z,190,156))
            buf.extend((40+20*self.spec["goals"][x],158,230,186,214,255))
        return bytes(buf)

    def step(self,answer):
        if self.status!="playing" or type(answer)!=list or len(answer)!=8:
            raise ValueError("action")
        point,table,controls,state,why,method,count,mask = answer
        if (len(table)!=49 or len(controls)!=7 or
            not all(type(z)==int and 0<=z<=9 for z in table) or
            not all(type(z)==int and 0<=z<7 for z in controls)):
            raise ValueError("response")
        if (state not in (0,1,2) or why not in ("confirm","watch","test","recheck","end")
            or method not in ("original","triangle","profile","residual") or type(count)!=int
            or mask not in range(4) or type(point)!=int):
            raise ValueError("state")
        if self.tick==28:
            if point!=-1 or why!="end":
                raise ValueError("last step")
            value = hits(truth(self.spec,self.m,self.tick),self.spec["goals"],controls)
            self.score = value*100//7
            self.status = "won" if value>=6 else "lost"
            return
        if not 0<=point<49:
            raise ValueError("probe")
        self.tick += 1
        self.obs.append([point,read(self.spec,self.m,self.tick,point)])


@lru_cache(None)
def production():
    out = []
    for t in catalogue():
        rows = [t[j:j+7] for j in range(0,49,7)]
        if all(len(set(r))>1 for r in rows) and any(
            tuple(sorted(r))!=r and tuple(sorted(r,reverse=True))!=r for r in rows):
            out.append(t)
    return out


def make(seed,mode):
    rng = random.Random(seed)
    old = rng.choice(production())
    d = build(old,seed,"notch" if seed%2==0 else "echo")
    return Watch(d,"X" if mode=="stress" else ["N","E1","E2","K"][seed%4])

# T42. Preserve the previous judge's production distribution, goals and RGB interface.
sensor = read


def read(d,m,t,j):
    if m!="B":
        return sensor(d,m,t,j)
    run,gap,again = d["burst"]
    u = t-d["start"]
    value = d["old"][j]
    if 0<=u<run or run+gap<=u<run+gap+again:
        return value+1 if value<9 else 8
    return value


class Adoption(Watch):
    def step(self,action):
        if (not isinstance(action,list) or len(action)!=12 or len(action[8])!=49
            or not all(type(z)==int and 0<=z<=9 for z in action[8])
            or type(action[9])!=str or type(action[10])!=int or not 0<=action[10]<=self.tick
            or not -4<=action[11]<=4):
            raise ValueError("adoption")
        super().step(action[:8])


def instance(old,seed,kind):
    d = build(old,seed,kind)
    rng = random.Random("burst-"+str(seed))
    d["burst"] = [rng.randint(2,5),rng.randint(1,3),rng.randint(1,4)]
    return d


def make(seed,mode):
    rng = random.Random(seed)
    old = rng.choice(production())
    d = instance(old,seed,"notch" if seed%2==0 else "echo")
    return Adoption(d,"X" if mode=="stress" else ["N","E1","E2","B","K"][seed%5])
