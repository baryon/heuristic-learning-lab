from functools import lru_cache
from itertools import permutations

FIXED = ("33401320", "44310231")
P = list(permutations(range(5)))
INDEX = {p:i for i,p in enumerate(P)}
COM = [[INDEX[tuple(p[i] for i in q)] for q in P] for p in P]
POS = [[p.index(x) for p in P] for x in range(5)]
KNOWN = (0, INDEX[(1,0,2,3,4)], INDEX[(2,0,1,3,4)])
ROOT = tuple((p,q,0) for p in range(120) for q in range(120))

# 以第二次及之后的读数作五进制下标。横线表示该路径未用。
BOOK = (
    ('44444'),
    ('-1132-1132-11323000122121'),
    ('-------234--234-213113303-------230--2342-13111103-------230--23421-3111133-00-2'
     '-2--1-1--1433-132332-3301-3304-33040030032222'),
    ('--------------------------------------20-1--022232-------------20--1-033302-----'
     '----0----0----444403-0001-0000-00003113314442-----------------------------------'
     '---201---022232-------------20--1-033302----0---------0----100003-0031-0033-0000'
     '1313414442--------------------------------------201---022232-------------20-1--0'
     '22202----0----0---------122202-0002-0003-00001100214442---------1----1-----00043'
     '---------0----------22200---------0----------22200----3----0----0-----44430-0024'
     '-0001-00240022244413-------042--1421142-40040-------042--1441142-13131-------040'
     '--2442241-22332-3143-3113-1110114143-441-0022-0044-00330333110042'),
)

def split(states, x, t):
    parts = [[] for _ in range(5)]
    pos = POS[x]
    for p,q,i in states:
        y = pos[i]
        r = p if y == 3 else q if y == 4 else KNOWN[y]
        parts[y].append((p,q,0 if t == 7 else COM[i][r]))
    return parts

@lru_cache(4096)
def candidates(history):
    if not history:
        return ROOT
    x,y = history[-1]
    return tuple(split(candidates(history[:-1]), x, len(history)-1)[y])

def ideal(n):
    if n < 2:
        return 0
    d, k = 0, 1
    while 5*k <= n:
        d += 1
        k *= 5
    return n*d + n-k + (n-k+3)//4

LB = [ideal(n) for n in range(14401)]

def reset_score(states):
    # 重置后的第一步启动未知规则，第二步才读到有用信息。
    n = len(states)
    if n < 2:
        return 0, 0
    best = (1000000,0)
    for j in (0,1):
        for a in POS:
            counts = [0]*5
            for s in states:
                counts[a[s[j]]] += 1
            score = 2*n + sum(LB[f] for f in counts)
            best = min(best, (score,3+j))
            if best[0] == n + LB[n]:
                return best
    return best

def plan(states, t):
    n = len(states)
    if n < 2:
        return 0,0
    if t == 8:
        return reset_score(states)
    best = (1000000,0)
    for x in range(5):
        parts = split(states,x,t)
        score = n + sum(plan(part,t+1)[0] for part in parts if len(part)>1)
        best = min(best,(score,x))
    return best

def greedy(states, t):
    best = None
    for x in range(5):
        parts = split(states,x,t)
        z = [len(s) for s in parts]
        d = sum(len({i for p,q,i in s}) for s in parts)
        k = (sum(v*v for v in z), -d, -z[3]-z[4], z[4], x)
        if best is None or k < best:
            best = k
    return best[-1]

def decide(history):
    t = len(history)
    states = candidates(history)
    if len(states) == 1:
        p,q,_ = states[0]
        return ''.join(map(str,P[p]+P[q]))
    if not states or t == 16:
        return None
    if t < 2:
        return (3,0)[t]
    if t < 6:
        key = 0
        for x,y in history[1:]:
            key = key*5+y
        value = BOOK[t-2][key]
        if value != '-':
            return int(value)
    if 6 <= t <= 8 and len(states) <= 240:
        return plan(states,t)[1]
    return greedy(states,t)

