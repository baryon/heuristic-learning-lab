"""Recompute scores, adoption simulations and repeated-batch uncertainty."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import difflib
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import (ROOT,LOCK,IDS,AUTHORS,CODES,SPLITS,FINAL,ARCH,run,source,rows,draw,casefile,result,
                  require,sealed,load,locked,policy,packet,prediction,feedback,ranking,obj)
TEST = FINAL[:-1]
GROUPS = [i+a for i in IDS for a in ["A",*AUTHORS]]
METHODS = ["first","last","half","train_gate","train_sample","extra_sample"]
CHOICES = ["never","always","first","last","train_gate","g0","extra_gate"]


def paired_rows(a,b):
    """Candidate minus parent. One tuple per shared opening, never two independent draws."""
    pairs = []
    for x,y in zip(a,b,strict=True):
        require(x["case"]==y["case"] and x["seed"]==y["seed"],"not paired")
        require(0<=x["score"]<=100 and 0<=y["score"]<=100,"score bounds")
        pairs.append(((y["status"]=="won")-(x["status"]=="won"),y["score"]-x["score"]))
    return pairs


def stats(pairs):
    gains = sum(y>0 for y,_ in pairs)
    losses = sum(y<0 for y,_ in pairs)
    net = gains-losses
    score = sum(y for _,y in pairs)
    return dict(n=len(pairs),gains=gains,losses=losses,net=net,score=score,
                better=int((net,score)>(0,0)),equal=int(net==0 and score==0))


def resampled_chance(pairs,batch_size=300,reps=10000):
    # One net win must outweigh even the most extreme possible total score change.
    scale = 100*batch_size+1
    values = [scale*w+s for w,s in pairs]
    rng = Random(3202)
    return sum(sum(rng.choices(values,k=batch_size))>0 for _ in range(reps))/reps


def brier(p,truth):
    return mean((p-y)**2 for y in truth)


def trace_comparison(i):
    dist = {}
    for k in FINAL:
        decisions = {a:load(result(i+a,k))["actions"] for a in ["A",*AUTHORS]}
        for a,b in combinations(decisions,2):
            entry = dist.setdefault(a+b,{"standard":0,"stress":0})
            entry["stress" if k=="stress" else "standard"] += sum(x!=y for x,y in
                    zip(decisions[a],decisions[b],strict=True))
    return dist


def study(g):
    i = g[0]
    p = {}
    for key in ("first","last"):
        p[key] = prediction(load(ARCH/g/(key+".json")))
    pairs = {k:paired_rows(rows(i+"A",k),rows(g,k)) for k in SPLITS}
    summary = {k:stats(v) for k,v in pairs.items()}
    standard = [d for k in TEST for d in pairs[k]]
    extra = pairs["confirm"]+pairs["validation"]
    outcomes = [summary[k]["better"] for k in TEST]
    p.update(half=0.5,train_gate=summary["train"]["better"],
             train_sample=resampled_chance(pairs["train"]),extra_sample=resampled_chance(extra))
    adoption = {k:p[k]>0.5 for k in ("first","last","train_gate")}
    adoption.update(never=False,always=True,extra_gate=bool(stats(extra)["better"]),
                    g0=all(summary[k]["better"] for k in SPLITS[:3]))
    return dict(forecasts=p,adopt=adoption,truth=outcomes,success=sum(outcomes),
                ties=sum(summary[k]["equal"] for k in TEST),brier={k:brier(v,outcomes) for k,v in p.items()},
                paired=summary,standard=stats(standard),extra=stats(extra),stress=summary["stress"],
                bytes=source(g).stat().st_size,submission_seconds=(sealed("source-"+g)-sealed("proposal-"+g))/1e9)


def difference(studies,reps=10000):
    groups = []
    for i in IDS:
        changes = []
        for a in AUTHORS:
            item = studies[i+a]
            p = item["forecasts"]
            changes.append([(p["last"]-y)**2-(p["first"]-y)**2 for y in item["truth"]])
        groups.append([mean(row) for row in zip(*changes,strict=True)])
    rng = Random(3201)
    boot = sorted(sum(sum(rng.choices(d,k=len(d))) for d in groups)/sum(map(len,groups)) for _ in range(reps))
    return dict(delta=mean(map(mean,groups)),lo=boot[reps//40-1],hi=boot[reps*39//40-1])

def selection(studies,key):
    picked = [g for g in CODES if studies[g]["adopt"][key]]
    result = dict(picked=picked)
    for split in ("standard","stress"):
        total = sum(studies[g][split]["n"] for g in CODES)
        scores = {k:sum(studies[g][split][k] for g in picked) for k in ("gains","losses","score","net")}
        result[split] = dict(**scores,n=total,win=scores["net"]/total,points=scores["score"]/total)
    return result


def check():
    locked()
    for i in IDS:
        draw(i,SPLITS,verify=True)
        packet(i,verify=True)
        require(LOCK["time"]<load(casefile(i,"train"))["time"]<sealed("packet-"+i),"initial packet")
        for g in [i+a for a in AUTHORS]:
            for k,parts in (("train",["train"]),("extra",["confirm","validation"])):
                require(feedback(g,parts)==load(ARCH/g/(k+".json")),"feedback mismatch")
            source_a = source(i+"A").read_text().splitlines(True)
            source_b = policy(source(g)).decode().splitlines(True)
            diff = difflib.unified_diff(source_a,source_b,"parent.py","candidate.py")
            require("".join(diff)==(ARCH/g/"changes.patch").read_text(),"diff")
            times = [sealed("packet-"+i)] + [sealed(x+"-"+g) for x in ("proposal","source","train","first")]
            times += [load(casefile(i,k))["time"] for k in ("confirm","validation")]
            times += [sealed("draw-"+i),sealed("extra-"+g),sealed("last-"+g)]
            times += [load(casefile(j,k))["time"] for j in IDS for k in FINAL]
            times += [sealed("draw-final"),sealed("finished")]
            require(all(a<b for a,b in zip(times,times[1:])),"chronology "+g)


def analyze(full=False):
    check()
    if full:
        run(GROUPS,SPLITS,rerun=True)
    with ProcessPoolExecutor(max_workers=len(CODES)) as pool:
        studies = dict(zip(CODES,pool.map(study,CODES),strict=True))
    scores = {m:mean(v["brier"][m] for v in studies.values()) for m in METHODS}
    choices = {k:selection(studies,k) for k in CHOICES}
    costs = {}
    counts = Counter()
    for g in GROUPS:
        costs[g] = sum(load(result(g,k))["seconds"] for k in SPLITS)
        counts.update(r["status"] for k in SPLITS for r in rows(g,k))
    require(sum(counts.values())==len(GROUPS)*sum(LOCK["sizes"].values()),"episode budget")
    parents = {i:dict(standard=ranking([r for k in TEST for r in rows(i+"A",k)]),
                      stress=ranking(rows(i+"A","stress"))) for i in IDS}
    return dict(studies=studies,parents=parents,brier=scores,primary=difference(studies),
                choices=choices,seconds=costs,status=dict(counts),actions={i:trace_comparison(i) for i in IDS})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--full",action="store_true")
    args = cli.parse_args()
    data = analyze(args.full)
    if args.record:
        obj(ROOT/"summary.json",data)
    require(data==load(ROOT/"summary.json"),"summary mismatch")
    print(data["status"],data["primary"],data["brier"])
    for g,s in data["studies"].items():
        print(g,s["success"],s["ties"],s["forecasts"]["first"],s["forecasts"]["last"],s["standard"])
