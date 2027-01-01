"""Only the host has the true mechanism. All identifiability calculations are post hoc."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
from statistics import mean,median
from operator import itemgetter


@lru_cache(None)
def catalogue():
    demo = retired()
    table = [[0]*10 for _ in range(49)]
    n = 0
    for device in J.population():
        if device in demo:
            continue
        bit = 1<<n
        n += 1
        for j,x in enumerate(device):
            table[j][x] |= bit
    return (1<<n)-1,table


def shrink(visible):
    mask,masks = catalogue()
    counts = []
    for j,y in visible:
        mask &= masks[j][y]
        counts.append(mask.bit_count())
    require(counts[-1]>0,"impossible device")
    return counts[1:]


def oracle(i):
    out = []
    for m,s,k in cases(i,"blind"):
        b = J.make(s,m)
        y = J.optimal(b.table,b.goals)
        for n in range(8):
            b.step([-1 if n<7 else -3,list(b.table),y])
        require(b.score==100 and b.status=="won" and b.case_id==k,"oracle")
        out.append(dict(variant=m,case=k,truth=list(b.table),goals=b.goals,controls=y,
                        status=b.status,score=b.score,ok=True,exact=True,unseen=40,controlled=7))
    return out


@lru_cache(None)
def draws(n):
    rng = random.Random(3901)
    return [itemgetter(*rng.choices(range(n),k=n)) for _ in range(10000)]


def interval(d):
    if max(d)==min(d):
        return [d[0],d[0]]
    samples = sorted(sum(f(d))/len(d) for f in draws(len(d)))
    return [samples[249],samples[9749]]


def delta(x,y,maximum):
    d = [100*(a-b)/maximum for a,b in zip(x,y,strict=True)]
    return dict(gains=sum(t>0 for t in d),losses=sum(t<0 for t in d),
                net=sum(x)-sum(y),pp=mean(d),ci=interval(d))


def paired(x,y):
    return {k:delta(list(map(f,x)),list(map(f,y)),v) for k,f,v in
            (("exact",itemgetter("exact"),1),("unseen",itemgetter("unseen"),40),
             ("wins",lambda r:r["ok"] and r["status"]=="won",1))}


def info(data,counts,truth):
    ok = [(r,c,d) for r,c,d in zip(data,counts,truth,strict=True) if r["ok"]]
    for r,c,d in ok:
        require(len(c)==8 and all(d["truth"][j]==v for j,v in r["visible"]),"observations")
    unique = sum(c[-1]==1 for _,c,_ in ok)
    stable = [r["stable"] for r,_,_ in ok if r["stable"] is not None]
    return dict(n=len(data),complete=len(ok),unique=unique,
        missed=sum(c[-1]==1 and not r["exact"] for r,c,d in ok),
        guessed=sum(c[-1]>1 and r["exact"] for r,c,d in ok),
        bits=mean(math.log2(c[0]/c[-1]) for r,c,d in ok) if ok else None,
        median_left=median(c[-1] for r,c,d in ok) if ok else None,
        stable_median=median(stable) if stable else None,
        stable_mean=mean(stable) if stable else None,
        stable_hist=[stable.count(j) for j in range(8)],
        unique_at=[sum(c[j]==1 for r,c,d in ok) for j in range(8)],
        exact_at=[sum(r["decisions"][j][0][1]==d["truth"] for r,c,d in ok) for j in range(8)],
        surprises=[sum(r["decisions"][j][0][1][r["visible"][j+2][0]]!=r["visible"][j+2][1]
                       for r,c,d in ok) for j in range(7)])


def analyse(i):
    record("freeze")
    s = select(i)
    require(s==load(ROOT/"freeze.json")[i],"frozen assignment")
    truth = oracle(i)
    oracle_path = folder(i)/"oracle.json"
    obj(oracle_path,truth)
    mapping = s["mapping"]
    blind = {v:rows(i,"blind",target) for v,target in mapping.items()}
    counts = {v:[shrink(r["visible"]) for r in records] for v,records in blind.items()}
    count_path = folder(i)/"identifiability.json"
    obj(count_path,counts)
    record(i+"-post",[oracle_path,count_path])
    results = dict(best=s["best"],modes={},train={},valid={},blind={})
    for g in ("train","valid","blind"):
        for v in mapping if g=="blind" else versions(i):
            results[g][v] = stats(i,g,mapping[v] if g=="blind" else v)
    for m in MODES:
        target = [d for d in truth if d["variant"]==m]
        diag = {}
        batch = {"D":target}
        for v,data in blind.items():
            batch[v] = [r for r in data if r["variant"]==m]
            diag[v] = info(batch[v],[c for r,c in zip(data,counts[v]) if r["variant"]==m],target)
        for a,v in s["best"].items():
            if v:
                batch[a] = batch[v]
                if a=="A":
                    for b in "BC":
                        batch[a+b] = batch[v+b]
                        if s["best"][b]:
                            for r,t in zip(batch[a+b],batch[s["best"][b]]):
                                if r["ok"] and t["ok"]:
                                    require(r["visible"]==t["visible"],"unpaired observation stream")
        pairs = ["A-C","A-B","B-C","A-AC","A-AB","AC-C","AB-B",
                 "A-A0","B-B0","C-C0","D-A","D-B","D-C"]
        comp = {p:paired(batch[x],batch[y]) for p in pairs for x,y in [p.split("-")]
                if x in batch and y in batch}
        results["modes"][m] = dict(info=diag,comparisons=comp,oracle=len(target))
    return results


def report():
    studies = {i:analyse(i) for i in REPS}
    pairs = {}
    for m in MODES:
        seq = [study["modes"][m]["comparisons"] for study in studies.values()]
        pairs[m] = {p:{k:mean(d[p][k]["pp"] for d in seq) for k in seq[0][p]}
                    for p in seq[0] if all(p in d for d in seq)}
    obj(ROOT/"summary.json",dict(reps=studies,equal_weight_pp=pairs))
    record("summary",[ROOT/"summary.json"])
    print(pairs["stress"].get("A-C"))


if __name__=="__main__":
    report()
