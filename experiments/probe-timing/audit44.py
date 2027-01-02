"""Independent timing and score checks, plus an exploratory explanation of lost points."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials44 import *
from audit43 import audit_one


def relocation():
    # Check all receipts that existed before moving the new study away from T5.
    tags = ["design","draw","VIT","SW","forks"]+[m+"-"+a for m in MODES for a in ARMS]
    tags.extend(m+"-all-"+str(i+1) for m,i in blocks())
    require({p.stem for p in (HERE/"original-seals").glob("*.json")}==set(tags),"original list")
    for tag in tags:
        name = tag+".json"
        before = (HERE/"original-seals"/name).read_bytes()
        shifted = before.replace(b'experiments/timing/',b'experiments/probe-timing/')
        require(shifted==(HERE/"seals"/name).read_bytes(),"receipt "+tag)
        seal(tag)


def schedule(v):
    # Count distinct positions added since the last proposal change.
    a = [x for x,w in v["actions"]]
    old = a[0][1]
    out = []
    for t in range(1,28):
        act = a[t]
        if act[3]!=2 or act[4]!="test" or act[8]==act[1] or act[8][act[0]]!=old[act[0]]:
            continue
        first = t
        while a[first-1][3]==2:
            first -= 1
        if not any(p[4]=="recheck" for p in a[first:t]):
            continue
        last = t
        while last>first and a[last-1][8]==act[8]:
            last -= 1
        used = {j for j,z in v["obs"][first-1:t]}
        initial = {j for j,z in v["obs"][first-1:last]}
        choices = [j for j in range(49) if j not in used and act[8][j]!=old[j]]
        if choices:
            k = min(choices,key=lambda j:(-abs(old[j]-act[8][j]),j))
            out.append((t,k,len(used-initial)))
    return out


def checks(m,d,n,group,raw,coins,rates,c):
    z = group["timing"][n]
    seq = schedule(raw["V"])
    require(seq==[(o["t"],o["k"],o["stable"]) for o in z["options"][:-1]],"all times")
    dates = [t-seq[0][0] for t,k,num in seq]
    require(z["T"]==(0 if seq else None),"first")
    require(z["S"]==next((w for w,(_,_,q) in zip(dates,seq) if q>=2),None),"stability")
    require(z["W"]==next((w for w in dates if coins[w]),None),"random time")
    # Backward induction does not use the stored probability weights.
    expected = group["V"][n]["score"]
    for w,opt in zip(reversed(dates),reversed(z["options"][:-1])):
        a,b = rates[w]
        expected = (a*opt["score"]+(b-a)*expected)/b
    require(abs(expected-z["expected"]["score"])<1e-8,"exact random score")
    points = {}
    for arm in ARMS:
        _,pts = audit_one(d,m,arm,raw[arm])
        require(sum(pts)==group[arm][n]["score"],"independent control score")
        points[arm] = pts
    if not seq:
        c["no_opportunity"] += 1
        return
    first = seq[0][0]+1
    window_end = d["start"]+15
    if first>window_end:
        c["only_late"] += 1
        return
    wait = z["S"]
    active = wait is not None and first+wait<=window_end
    label = ("same" if wait==0 else "never" if wait is None else "delayed" if active else "late")
    delta = sum(points["S"])-sum(points["T"])
    c[label] += 1
    c[label+"_points"] += delta
    if wait==0:
        require(raw["S"]["obs"]==raw["T"]["obs"] and points["S"]==points["T"],"same date")
    cutoff = first+wait-d["start"] if active else 16
    before = sum(points["S"][:cutoff])-sum(points["T"][:cutoff])
    c["before"] += before
    c["after"] += delta-before
    correct = raw["V"]["actions"][first-1][0][8]==W.truth(d,m,first)
    cat = "ready" if correct else "incomplete"
    c[cat] += 1
    c[cat+"_points"] += delta
    c[cat+"_won"] += int(delta>0)
    c[cat+"_lost"] += int(delta<0)
    c[cat+"_correct_gain"] += group["S"][n]["correct16"]-group["T"][n]["correct16"]
    if active:
        ready = raw["V"]["actions"][first+wait-1][0][8]==W.truth(d,m,first+wait)
        c["stable_correct"] += int(ready)
        c["stable_wrong"] += int(not ready)
        c["stable_wrong_accepted"] += int(not ready and raw["S"]["actions"][first+wait][0][9]=="validated")


def audit(write=False):
    relocation()
    seal("scored")
    data,summary = load(HERE/"scores.json"),load(HERE/"summary.json")
    out = {}
    rows,coins = devices(),load(HERE/"coins.json")
    rates = load(HERE/"hazards.json")["probabilities"]
    for m in MODES:
        records = {a:read(path(m,a)) for a in ARMS}
        c = Counter()
        for n,d in enumerate(rows):
            checks(m,d,n,data[m],{a:r[n] for a,r in records.items()},coins[n],rates,c)
        require(abs(c["before"]+c["after"]-N*summary[m]["pairs"]["ST"]["points"])<1e-6,"decomposition")
        print(m,"verified",N,"pairs, S-T before",c["before"],"after",c["after"],flush=True)
        out[m] = dict(c)
    x = data["X"]
    st = [r["score"]-q["score"] for r,q in zip(x["S"],x["T"])]
    sw = [r["score"]-q["expected"]["score"] for r,q in zip(x["S"],x["timing"])]
    rng = random.Random(4401)
    boots = [[],[]]
    for _ in range(10000):
        ids = [int(N*rng.random()) for j in range(N)]
        for ys,ds in zip(boots,(st,sw)):
            ys.append(sum(ds[i] for i in ids)/N)
    for ys,expected in zip(boots,(summary["X"]["pairs"]["ST"],summary["X"]["S_minus_expected"])):
        ys.sort()
        require([ys[249],ys[9749]]==expected["ci"],"interval")
    p = HERE/"audit.json"
    if write:
        obj(p,out)
    require(load(p)==out,"decomposition")
    seal("audit",[HERE/"audit44.py",p])


if __name__=="__main__":
    audit("--record" in sys.argv)
