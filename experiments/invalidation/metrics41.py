"""Evidence-only diagnosis, clocked paired outcomes and false-update costs."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
from statistics import mean,median
from operator import itemgetter


@lru_cache(None)
def masks():
    lookup = [[0]*10 for j in range(49)]
    indexes = {}
    for i,t in enumerate(W.catalogue()):
        indexes[t] = i
        for j,z in enumerate(t):
            lookup[j][z] |= 1<<i
    return indexes,lookup,(1<<len(indexes))-1


@lru_cache(None)
def one_band(old):
    ids = masks()[0]
    f,g = W.catalogue()[old]
    profiles = set(a for a,b in W.catalogue().values())
    return sum(1<<ids[t] for t in ({W.surface(p,g) for p in profiles}|
                                    {W.surface(f,p) for p in profiles}) if t!=old)


def unique(old,obs):
    # Independent range check. A nonsaturated reading fixes the new line,
    # a saturated reading permits multiple values with the same output.
    f,g = W.catalogue()[tuple(old)]
    result = set()
    for axis in (0,1):
        idx = [x+y if axis else x-y+6 for x in range(7) for y in range(7)]
        background = [f[x-y+6] if axis else g[x+y] for x in range(7) for y in range(7)]
        valid = [set(range(10)) for j in range(13)]
        for j,z in obs:
            valid[idx[j]] &= {v for v in range(10) if min(9,v+background[j])==z}
        if not all(valid):
            continue
        for extreme in (min,max):
            result.add(tuple(min(9,extreme(valid[k])+background[j]) for j,k in enumerate(idx)))
    require(result,"true model outside free profiles")
    return len(result)==1


def first(flags):
    return next((k for k,x in enumerate(flags,1) if x),None)


def grade(d,m,a,r):
    base,tau = d["old"],d["start"]
    b = W.Watch(d,m)
    if a=="F":
        original = [0,base,J.optimal(base,d["goals"]),0,"watch","original",-1,0]
        acts = [original]*(LIMIT+1)
        obs = []
    else:
        acts = [act for act,reason in r["decisions"]]
        obs = r["obs"]
        require(len(acts)==len(r["us"]) and len(acts)<=LIMIT+1,"actions")
        if not r["error"]:
            require(r["mode"]=="seccomp" and len(acts)==29 and len(obs)==28,"execution")
        for tick,act in enumerate(acts):
            j = actual(a,act,d,b.obs)
            b.step([j,*act[1:]])
            if tick<LIMIT:
                require(b.obs[-1]==obs[tick],"sensor")
            if tick<tau:
                require(act[1]==base and act[3]==0,"early change")
            if act[3]==0:
                require(act[1]==base,"unannounced update")
    idx,lookup,whole = masks()
    local = one_band(tuple(base))
    evidence = []
    frames = []
    persistent = m in ("K","X")
    target = d[m] if persistent else base
    for t in range(tau,tau+16):
        if t>len(obs):
            discord = False
        else:
            j,z = obs[t-1]
            discord = z!=base[j]
            if persistent and (discord or evidence):
                evidence.append((j,z))
                whole &= lookup[j][z]
                local &= lookup[j][z]
        act = acts[t] if t<len(acts) else None
        if act and a!="F" and persistent and act[3]==2:
            require(evidence and act[6]==local.bit_count(),"single-band witness")
            if act[5]=="profile":
                require(not local and all(act[1][j]==z for j,z in evidence),"unsupported profile")
        errors = sum(x!=y for x,y in zip(target,act[1])) if act else 49
        hits = J.hits(target,d["goals"],act[2]) if act else 0
        frames.append(dict(discord=discord,alarm=bool(act and act[3]==2),
            changed=bool(act and act[1]!=base),correct=errors==0,
            errors=errors,hits=hits,loss=100-hits*100//7,win=hits>=6,
            profile=bool(act and act[5]=="profile"),
            local=local.bit_count() if evidence else None,
            whole=whole.bit_count() if evidence else None,
            unique=unique(base,evidence) if t in (tau+11,tau+15) and evidence else False))
    def event(key):
        return first([r[key] for r in frames])
    def cutoff(key):
        return first([r[key]==0 for r in frames])
    last_bad = max([0]+[k for k,z in enumerate(frames,1) if not z["correct"]])
    recovered = last_bad+1 if last_bad<16 else None
    dct = dict(suspicion=event("discord"),alarm=event("alarm"),change=event("changed"),
               profile=event("profile"),unfit=cutoff("local"),rejected=cutoff("whole"),
               restored=recovered,alarm17=event("alarm") or 17,recovery17=recovered or 17,
               errors=sum(q["errors"] for q in frames),loss=sum(q["loss"] for q in frames),
               changed_steps=sum(q["changed"] for q in frames),bad=sum(not q["win"] for q in frames),
               affected=sum(x!=y for x,y in zip(target,base)))
    for h in (12,16):
        row = frames[h-1]
        for k in ("correct","win","unique","whole","local","hits"):
            dct[k+str(h)] = row[k]
    return dct


@lru_cache(None)
def draws(n):
    rng = random.Random(4101)
    return [itemgetter(*rng.choices(range(n),k=n)) for _ in range(10000)]


def compare(x,y,key):
    d = [a[key]-b[key] for a,b in zip(x,y,strict=True)]
    n = len(d)
    boot = sorted(sum(f(d)) for f in draws(n)) if max(d)!=min(d) else [sum(d)]*10000
    return dict(gain=sum(z>0 for z in d),regression=sum(z<0 for z in d),net=sum(d),
                pp=sum(d)*100/n,ci=[boot[k]*100/n for k in (249,9749)])


def summary(seq):
    result = dict(n=len(seq))
    for key in ("suspicion","alarm","change","profile","unfit","rejected","restored"):
        values = [r[key] for r in seq if r[key] is not None]
        result[key] = len(values)
        result[key+"_median"] = median(values) if values else None
    for key in ("alarm17","recovery17","errors","loss","changed_steps","bad","affected"):
        result[key] = mean(r[key] for r in seq)
    for h in (12,16):
        for key in ("correct","win","unique"):
            result[key+str(h)] = sum(r[key+str(h)] for r in seq)
        for key in ("whole","local"):
            result[key+str(h)] = sum(r[key+str(h)]==0 for r in seq)
    return result


def collect(write=False):
    cases = draw(True)
    scores = {}
    results = {}
    costs = {}
    for m in MODES:
        group = {}
        batches = {}
        costs[m] = {}
        for a in ARMS+"F":
            if a=="F":
                raw = [None]*N
            else:
                seal("run-"+a+m)
                raw = batches[a] = load(path(a,m))
                times = [x for r in raw for x in r["us"]]
                costs[m][a] = dict(frames=len(times),errors=sum(bool(r["error"]) for r in raw),
                    max_us=max(times,default=None),p95_us=sorted(times)[math.ceil(.95*len(times))-1] if times else None)
            group[a] = [grade(d,m,a,r) for d,r in zip(cases,raw,strict=True)]
        for i in range(N):
            for a in "RS":
                r,s = batches["A"][i],batches[a][i]
                if not (r["error"] or s["error"]):
                    k = next((j for j,(act,_) in enumerate(r["decisions"]) if act[3]==2),LIMIT)
                    require(r["obs"][:k]==s["obs"][:k] and group[a][i]["alarm"]==group["A"][i]["alarm"],
                            "unequal surveillance")
        scores[m] = group
        z = {a:summary(seq) for a,seq in group.items()}
        z["pairs"] = {"A-"+a:{key:compare(group["A"],group[a],key)
                        for key in ("correct12","correct16","win12")} for a in "RSITF"}
        if m=="X":
            z["kinds"] = {}
            for kind in ("notch","echo"):
                small = {a:[r for r,d in zip(seq,cases) if d["kind"]==kind] for a,seq in group.items()}
                z["kinds"][kind] = {a:summary(seq) for a,seq in small.items()}
                z["kinds"][kind]["pair"] = compare(small["A"],small["R"],"correct12")
        results[m] = z
        print(m,[(a,z[a]["alarm"],z[a]["correct12"],z[a]["correct16"]) for a in ARMS+"F"],flush=True)
    results["costs"] = costs
    for name,data in (("scores",scores),("summary",results)):
        p = HERE/(name+".json")
        if write:
            obj(p,data)
        require(load(p)==data,name)
    seal("scored",[HERE/"scores.json",HERE/"summary.json"])
    print("primary",results["X"]["pairs"]["A-R"]["correct12"])


if __name__=="__main__":
    collect("--record" in sys.argv)
