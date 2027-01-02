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
