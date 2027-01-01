"""Score every precommitted choice on the same sealed openings."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from coordinate import (ROOT,MAP,CODES,ALL,IDS,PANELS,PEOPLE,DEV,TEST,FINAL,SIZES,LOCK,
                        path_for,validate,rows,batches,draw,stamp,check_lock,casefile,
                        stats,paired_rows,brier,load,require,obj,result,run,source)

PRED = ["extra_first","extra_last","control_first","control_last"]
RULES = PRED+["never","always","train","extra","pooled","g0"]


def design():
    check_lock()
    draw(DEV+FINAL,True)
    t0 = stamp("map",[MAP],True)
    start = stamp("ready",[casefile(i,k) for i in IDS for k in DEV]+batches(DEV),True)
    finish = stamp("analysis",[ROOT/"score.py"],True)
    end = stamp("final",[casefile(i,k) for i in IDS for k in FINAL],True)
    done = stamp("finished",batches(FINAL),True)
    require(end<done,"final evaluation")
    for i in IDS:
        for k in DEV+FINAL:
            t = load(casefile(i,k))["time"]
            require(t0<t<start if k in DEV else finish<t<end,"draw timing")
    data = {}
    for j,group in load(MAP).items():
        coin = path_for(j,"coin")
        split = stamp("coin"+j,[coin],True)
        who = load(coin)["extra"]
        require(who in [j+a for a in PEOPLE],"allocation")
        for g in group:
            data[g] = dict(panel=j,extra=who,p={})
        for a in PEOPLE:
            p = j+a
            arm = "extra" if p==who else "control"
            for name in ["first","last"]:
                path = path_for(p,name)
                t = stamp(name+p,[path],True)
                require(start<t<split if name=="first" else split<t<finish,"review timing")
                doc = load(path)
                validate(doc)
                for g in group:
                    data[g]["p"][arm+"_"+name] = doc[g[0]]["p"]
    return data,dict(total=(done-load(LOCK)["time"])/1e9,review=(finish-start)/1e9,
                     evaluation=sum(load(p)["seconds"] for p in batches(DEV+FINAL)))


def label(wins,losses):
    if wins>=6:
        return "improved"
    return "harmful" if losses>=6 else "unclear"


def study(g,review):
    pairs = {k:paired_rows(rows(g[0]+"A",k),rows(g,k)) for k in DEV+FINAL}
    summary = {k:stats(v) for k,v in pairs.items()}
    for name,keys in [("extra",DEV[1:]),("pooled",DEV),("standard",TEST)]:
        summary[name] = stats([r for k in keys for r in pairs[k]])
    outcomes = [summary[k]["better"] for k in TEST]
    wins = sum(outcomes)
    ties = sum(summary[k]["equal"] for k in TEST)
    losses = len(TEST)-wins-ties
    choose = {m:p>.5 for m,p in review["p"].items()}
    choose.update(never=False,always=True,g0=all(summary[k]["better"] for k in DEV))
    for k in ["train","extra","pooled"]:
        choose[k] = bool(summary[k]["better"])
    return dict(**review,source=str(source(g).relative_to(ROOT.parent)),paired=summary,
                brier={m:brier(review["p"][m],outcomes) for m in PRED},
                wins=wins,ties=ties,losses=losses,label=label(wins,losses),choose=choose)

def randomization(deltas):
    observed = sum(deltas)
    extreme = sum(abs(sum(s*x for s,x in zip(signs,deltas)))>=abs(observed)-1e-12
                  for signs in product([-1,1],repeat=len(deltas)))
    n = 2**len(deltas)
    return dict(panel=deltas,delta=observed/len(deltas),extreme=extreme,n=n,p=extreme/n)


def adopt(data,key):
    keep = [g for g,r in data.items() if r["choose"][key]]
    bad = [g for g,r in data.items() if r["label"]=="harmful"]
    good = [g for g,r in data.items() if r["label"]=="improved"]
    out = dict(picked=keep,false_accept=[g for g in bad if g in keep],
               false_reject=[g for g in good if g not in keep])
    for name in ["standard","stress"]:
        total = sum(v["paired"][name]["n"] for v in data.values())
        change = {k:sum(data[g]["paired"][name][k] for g in keep)
                  for k in ["gains","losses","net","score"]}
        out[name] = dict(n=total,points=change["score"]/total,**change)
    return out


def report(data):
    counts = Counter(v["label"] for v in data.values())
    return dict(labels={l:counts[l] for l in ["improved","harmful","unclear"]},
                brier={m:mean(v["brier"][m] for v in data.values()) for m in PRED},
                choices={k:adopt(data,k) for k in RULES})


def analyze(full=False):
    reviews,times = design()
    if full:
        run(DEV+FINAL,True)
    data = {g:study(g,reviews[g]) for g in CODES}
    deltas = []
    for j in PANELS:
        errors = [r["brier"] for r in data.values() if r["panel"]==j]
        require(len(errors)==3,"panel size")
        deltas.append(mean((b["extra_last"]-b["extra_first"])-(b["control_last"]-b["control_first"])
                           for b in errors))
    counts = Counter(r["status"] for g in ALL for k in DEV+FINAL for r in rows(g,k))
    require(sum(counts.values())==len(ALL)*sum(SIZES.values()),"total")
    subsets = {"all":CODES,"historical":[g for g in CODES if g[1]<"6"],
               "constructed":[g for g in CODES if g[1]>="6"]}
    return dict(primary=randomization(deltas),status=dict(counts),seconds=times,
                subsets={k:report({g:data[g] for g in gs}) for k,gs in subsets.items()},studies=data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--full",action="store_true")
    args = cli.parse_args()
    data = analyze(args.full)
    out = ROOT/"summary.json"
    if args.record:
        obj(out,data)
    require(load(out)==data,"summary mismatch")
    print(data["status"],data["primary"])
    for key,d in data["subsets"].items():
        print(key,d["labels"],d["brier"])
