"""Controller for developer-constructed scenarios. The program gets RGB only."""
from functools import lru_cache
from itertools import product


def band(c,h,b):
    return [max(0,h-b*abs(j-c)) for j in range(13)]


def table(f,g):
    return [min(9,f[x-y+6]+g[x+y]) for x in range(7) for y in range(7)]


@lru_cache(None)
def family():
    shapes = [band(*p) for p in product(range(3,10),range(3,7),range(1,4))]
    result = {bytes(table(f,g)):(f,g) for f in shapes for g in shapes}
    assert len(result)==7056
    return result


def vector(v,n):
    return type(v)==list and len(v)==n and all(type(x)==int and 0<=x<=9 for x in v)


def scope(s):
    if type(s)!=dict or set(s)!={"p","q","g","events","noise"} or not vector(s["g"],7):
        return "invalid"
    for p in [s["p"],s["q"]]:
        if not vector(p,3) or not (3<=p[0]<=9 and 3<=p[1]<=6 and 1<=p[2]<=3):
            return "invalid"
    f,g = band(*s["p"]),band(*s["q"])
    base = table(f,g)
    rows = [base[i:i+7] for i in range(0,49,7)]
    if any(len(set(r))==1 for r in rows) or all(r==sorted(r) or r==sorted(r,reverse=True) for r in rows):
        return "invalid"
    e,n = s["events"],s["noise"]
    if not all(type(z)==list and len(z)<=28 for z in (e,n)):
        return "invalid"
    if any(type(item)!=list or len(item)!=k for seq,k in ((e,3),(n,2)) for item in seq):
        return "invalid"
    last = 0
    for t,a,v in e:
        if type(t)!=int or not last<t<=28 or type(a)!=int or a not in (0,1) or not vector(v,13):
            return "invalid"
        last = t
    last = 0
    for t,length in n:
        if type(t)!=int or type(length)!=int or not last<t<=28 or length<1 or t+length>29:
            return "invalid"
        last = t+length-1
    if not e:
        if not n:
            return "core"
        t,r = n[0]
        ok = len(n)==1 and r in (1,2) or len(n)==2 and 2<=r<=5 and 1<=n[1][0]-t-r<=3 and 1<=n[1][1]<=4
        return "core" if 5<=t<=12 and ok else "extra"
    if n or len(e)!=1 or not 5<=e[0][0]<=12:
        return "extra"
    t,a,v = e[0]
    c,h,b = s["q" if a else "p"]
    new = table(f,v) if a else table(v,g)
    u = [f,g][a]
    if new==base:
        return "extra"
    if bytes(new) in family():
        return "core" if any(v==band(k,h,b) for k in (c-1,c+1) if 3<=k<=9) else "extra"
    if sum(i!=j for i,j in zip(u,v))==1 and sum(v)<sum(u):
        return "core"
    for k,z,l in product(range(2,11),range(2,6),range(1,3)):
        if abs(k-c)>=3 and v==[min(9,x+y) for x,y in zip(u,band(k,z,l))]:
            return "core"
    return "extra"


def sensor(s,t,j):
    b = [band(*s["p"]),band(*s["q"])]
    for step,a,v in s["events"]:
        if step<=t:
            b[a]=v
    truth = table(*b)
    z = truth[j]
    if any(beg<=t<beg+length for beg,length in s["noise"]):
        z = z+1 if z<9 else 8
    return truth,z


def rgb(g,truth,j,z):
    return bytes(i for x in range(7) for y in range(9) for i in
        ((40+20*g[x],158,230) if y==7 else (186,214,255) if y==8 else
         (40+20*truth[7*x+y],190,156) if j is None else
         (40+20*z,190,156) if 7*x+y==j else (20,35,55)))


def score(t,g,y):
    return sum(abs(t[x*7+j]-g[x])==min(abs(z-g[x]) for z in t[7*x:7*x+7]) for x,j in enumerate(y))


def play(s,decide):
    j = None
    trace = []
    for t in range(29):
        truth,z = sensor(s,t,j or 0)
        a,why = decide(rgb(s["g"],truth,j,z))
        trace.append([j,z if t else None,a,why])
        j = a[0]
    hits = score(truth,s["g"],a[2])
    return dict(win=hits>=6,hits=hits,steps=29,trace=trace)


def witness(s):
    # Fixed visible-only alternatives. Recover original decomposition from frame 0.
    old = table(band(*s["p"]),band(*s["q"]))
    f,g = family()[bytes(old)]
    for a in (None,0,1):
        p = old[:]
        probes = [0]*28
        if a is not None:
            axis = [j//7+j%7 if a else j//7-j%7+6 for j in range(49)]
            bg = [f[j//7-j%7+6] if a else g[j//7+j%7] for j in range(49)]
            for k in range(13):
                j = min((i for i in range(49) if axis[i]==k),key=lambda i:bg[i])
                probes[15+k]=j
                _,z = sensor(s,16+k,j)
                for i in range(49):
                    if axis[i]==k:
                        p[i]=min(9,max(0,z-bg[j])+bg[i])
        y=[min(range(7),key=lambda j:abs(p[x*7+j]-v)) for x,v in enumerate(s["g"])]
        hits=score(sensor(s,28,0)[0],s["g"],y)
        if hits>=6:
            return dict(method=["base","first","second"][(a+1 if a!=None else 0)],probes=probes,controls=y,hits=hits)
    return None
