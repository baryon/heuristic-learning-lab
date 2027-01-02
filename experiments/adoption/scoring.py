"""Score releases against truth; the scoring process never participates in adoption."""
from pathlib import Path
import sys
from operator import itemgetter
from statistics import mean,median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *


def grade(d,m,r,reference):
    start = d["start"]
    old = digits(d["old"])
    target = d[m] if m in ("K","X") else d["old"]
    controls = previous.J.optimal(d["old"],d["goals"])
    fixed = (100*previous.J.hits(target,d["goals"],controls)//7)*16
    records = r["decisions"] if r else [[old,digits(controls),"old",0,0]]*(LIMIT+1)
    alarms = reference["proposals"]
    good,wins,changes,invalid,wrong,step_score = [],[],[],[],[],[]
    for t in range(start,start+16):
        if t<len(records):
            p,c,event,origin,margin = records[t]
            values = list(map(int,p))
            require(previous.J.optimal(values,d["goals"])==list(map(int,c)),"inconsistent controls")
            hits = previous.J.hits(target,d["goals"],list(map(int,c)))
            errors = sum(x!=y for x,y in zip(values,target))
            touched = p!=old
            damaged = sum(x!=y and z==y for x,y,z in zip(values,target,d["old"]))
        else:
            hits,errors,touched,damaged = 0,49,False,49
        step_score.append(100*hits//7)
        wins.append(hits>=6)
        changes.append(touched)
        wrong.append(errors)
        good.append(errors==0)
        invalid.append(damaged)
    score = sum(step_score)
    last_wrong = max([0]+[i+1 for i,x in enumerate(good) if not x])
    first = next((i+1 for i,v in enumerate(changes) if v),None)
    alarm = next((i+1 for i,p in enumerate(alarms[start:start+16]) if p[1]==2),None) if r else None
    return dict(score=score,delta=score-fixed,harm=score<fixed,benefit=score>fixed,
                deficit=max(0,fixed-score),surplus=max(0,score-fixed),
                changed=first is not None,steps=sum(changes),first=first,alarm=alarm,
                errors=sum(wrong),damaged=sum(invalid),correct12=good[11],correct16=good[15],
                win12=wins[11],win16=wins[15],wins=sum(wins),
                recovery17=last_wrong+1,regressed=good[11] and not good[15])


def describe(data):
    n = len(data)
    z = dict(n=n)
    for k in ("harm","benefit","changed","correct12","correct16","win12","win16","regressed"):
        z[k] = sum(r[k] for r in data)
    z["tied"] = n-z["harm"]-z["benefit"]
    for k in ("score","delta","damaged","errors","wins","steps","recovery17"):
        z[k] = mean(r[k] for r in data)
    for k in ("deficit","surplus"):
        z[k] = sum(r[k] for r in data)
    for k in ("first","alarm","recovery17"):
        vals = [r[k] for r in data if r[k] is not None and r[k]<17]
        z[k+"_median"] = median(vals) if vals else None
        z[k+"_count"] = len(vals)
    return z


@lru_cache(None)
def draws(n):
    rng = random.Random(4201)
    labels = tuple(range(n))
    return [itemgetter(*rng.choices(labels,k=n)) for _ in range(10000)]


def interval(v,scale):
    if min(v)==max(v):
        return [v[0]*scale]*2
    totals = sorted(sum(f(v)) for f in draws(len(v)))
    return [totals[i]*scale/len(v) for i in (249,9749)]


def contrast(new,immediate):
    risk = [i["harm"]-n["harm"] for n,i in zip(new,immediate,strict=True)]
    points = [n["score"]-i["score"] for n,i in zip(new,immediate)]
    return dict(prevented=risk.count(1),introduced=risk.count(-1),risk_pp=100*mean(risk),
                risk_ci=interval(risk,100),points=mean(points),points_ci=interval(points,1),
                improved=sum(x>0 for x in points),worse=sum(x<0 for x in points))


def summarize(group):
    z = {a:describe(seq) for a,seq in group.items()}
    z["vs_I"] = {a:contrast(group[a],group["I"]) for a in "VLD"}
    return z


def score(write=False):
    seal("alternatives")
    summary,all_rows = {},{}
    historical = load(OLD/"scores.json")
    for phase,modes in PHASES.items():
        devices = cases(phase)
        summary[phase],all_rows[phase] = {},{}
        for m in modes:
            group,cost = {},{}
            ref = load(location(phase,m,"I"))
            for a in ARMS+"F":
                data = load(location(phase,m,a)) if a!="F" else [None]*N
                if a!="F":
                    seal("-".join((phase,m,a)))
                    same(data,ref,phase,m,a)
                    timings = sorted(u for r in data for u in r["us"])
                    cost[a] = dict(frames=len(timings),failures=sum(bool(r["error"]) for r in data),
                                 p95_us=timings[math.ceil(.95*len(timings))-1] if timings else None,
                                 max_us=max(timings,default=None))
                rows = [grade(d,m,r,ori) for d,r,ori in zip(devices,data,ref,strict=True)]
                if phase=="history" and a=="I":
                    for now,old in zip(rows,historical[m]["A"],strict=True):
                        require(now["score"]==1600-old["loss"] and now["errors"]==old["errors"]
                            and now["correct12"]==old["correct12"] and now["recovery17"]==old["recovery17"],
                            "T41 immediate mismatch")
                group[a] = rows
            all_rows[phase][m] = group
            z = summary[phase][m] = summarize(group)
            z["cost"] = cost
            if m=="X":
                z["types"] = {kind:summarize({a:[r for d,r in zip(devices,seq) if d["kind"]==kind]
                               for a,seq in group.items()}) for kind in ("notch","echo")}
            print(phase,m,"harm, mean delta, exact at 12",
                  [(a,z[a]["harm"],round(z[a]["delta"],2),z[a]["correct12"]) for a in ARMS],flush=True)
    result = summary["new"]["X"]["vs_I"]["V"]
    summary["recommend_validation"] = result["risk_ci"][0]>0 and result["points"]>=0
    for key,data in (("scores",all_rows),("summary",summary)):
        f = HERE/(key+".json")
        if write:
            obj(f,data)
        require(load(f)==data,key)
    seal("scored",[HERE/"scores.json",HERE/"summary.json"])
    print("primary",result,"recommend",summary["recommend_validation"])


if __name__=="__main__":
    score("--record" in sys.argv)
