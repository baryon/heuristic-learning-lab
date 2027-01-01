"""Paired tests, counterexample yield and three-arm decisions, with locked chronology."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import (ARM,ROOT,IDS,KEYS,CODES,PARENTS,LOCK,REC,MAP,TEST,FINAL,source,lock,
                   seal,casefile,draw,groups,train_files,first_files,local,validate,load,
                   selection,jobs_for,final_jobs,result,rows,run,require,obj,scenes,ranks,pick,
                   stats,paired_rows,both,brier)

METHODS = [a+"_"+t for a in ARM for t in ("first","last")]
RULES = METHODS+["always","never","active","random"]


def audit():
    lock()
    panel = load(MAP)
    require(groups()==panel,"admission")
    draws = [i+k for i in IDS for k in ["train"]+FINAL]+[j[0]+"pool"+j[1] for j in panel]
    require(set(draws)=={i+k for i in IDS for k in KEYS if casefile(i,k).exists()},"draw list")
    draw(draws,True)
    start = load(LOCK)["time"]
    train = seal("train",train_files(),True)
    analysis = seal("analysis",[ROOT/"score.py"],True)
    test = seal("final",[casefile(i,k) for i in IDS for k in FINAL],True)
    end = seal("finished",[result(*job) for job in final_jobs()],True)
    require(train<analysis<test<end,"final chronology")
    for i in IDS:
        require(start<load(casefile(i,"train"))["time"]<train,"training")
        for k in FINAL:
            require(analysis<load(casefile(i,k))["time"]<test,"premature test")
    jobs = [(g,"train",False) for g in PARENTS+CODES]
    for j in panel:
        d = REC/j
        arms = load(d/"arms.json")
        require(sorted(arms)==[j+a for a in "BCD"] and sorted(arms.values())==sorted(ARM),"allocation")
        at = seal("arms"+j,[d/"arms.json"],True)
        f = casefile(j[0],"pool"+j[1])
        chosen = seal("draw"+j,[f,d/"selection.json",d/"uniform.json"],True)
        sent = seal("send"+j,[result(*job) for job in jobs_for(j)],True)
        require(at<load(f)["time"]<chosen<sent,"pool timing")
        require(selection(j)==load(d/"selection.json"),"changed sample")
        for p in arms:
            before = seal("first"+p,first_files(p),True)
            after = seal("last"+p,[REC/p/"last.json"],True)
            require(train<before<at and sent<after<analysis,"review order")
            validate(j,load(REC/p/"first.json"),True)
            validate(j,load(REC/p/"last.json"),False)
        jobs.extend(jobs_for(j))
    jobs.extend(final_jobs())
    times = dict(total=(end-start)/1e9,review=(analysis-train)/1e9,
                 evaluation=sum(load(result(*job))["seconds"] for job in jobs))
    return jobs,times


def measure(pairs):
    return dict(**stats(pairs),score_down=sum(s<0 for _,s in pairs),score_up=sum(s>0 for _,s in pairs))


def partition(values,scores):
    require(len(values)==len(scores) and len(scores)%5==0,"strata size")
    top = set(pick(scores,len(scores)//5))
    return {name:measure([v for n,v in enumerate(values) if (n in top)==inside])
            for name,inside in [("top",True),("rest",False)]}


def label(wins,losses):
    if wins>=6:
        return "improved"
    return "harmful" if losses>=6 else "unclear"


def study(j,key,g):
    arms = load(REC/j/"arms.json")
    who = {a:p for p,a in arms.items()}
    p = {a+"_"+k:load(REC/who[a]/(k+".json"))[key]["p"]
         for a in ARM for k in ("first","last")}
    pairs = {k:paired_rows(*both(g,k)) for k in ["train","active","random"]+FINAL}
    info = {k:measure(v) for k,v in pairs.items()}
    standard = [v for k in TEST for v in pairs[k]]
    info["standard"] = measure(standard)
    truth = [info[k]["better"] for k in TEST]
    wins,ties = sum(truth),sum(info[k]["equal"] for k in TEST)
    losses = 10-wins-ties
    ratings = {m:brier(prob,truth) for m,prob in p.items()}
    choose = {m:q>.5 for m,q in p.items()}
    choose.update(always=True,never=False,active=bool(info["active"]["better"]),
                  random=bool(info["random"]["better"]))
    planner = REC/who["active"]
    limit = load(planner/"first.json")[key]["limit"]
    indices = load(REC/j/"selection.json")[g]
    scores = [v for k in TEST for v in ranks(planner/"rank.py",key,scenes(g[0],k))]
    return dict(panel=j,key=key,reviewer=who,source=str(source(g).relative_to(ROOT.parent)),p=p,brier=ratings,
                choose=choose,paired=info,wins=wins,ties=ties,losses=losses,label=label(wins,losses),
                strata=partition(standard,scores),limit=limit,hit=info["active"]["losses"]>=limit,
                overlap=len(set(indices["active"])&set(indices["random"])),distinct=len(set(scores)))


def compare(studies):
    if not studies:
        return None
    effects = {}
    for g,r in studies.items():
        b = r["brier"]
        diff = (b["active_last"]-b["active_first"])-(b["random_last"]-b["random_first"])
        j = r["panel"]
        effects[j] = effects.get(j,0.)+diff/len(studies)
    observed = sum(effects.values())
    k = len(effects)
    extreme = sum(abs(sum(s*x for s,x in zip(signs,effects.values())))>=abs(observed)-1e-12
                  for signs in product([-1,1],repeat=k))
    return dict(contributions=effects,delta=observed,extreme=extreme,n=2**k,p=extreme/(2**k))


def decision(data,key):
    keep = [g for g,r in data.items() if r["choose"][key]]
    out = dict(picked=keep,
               false_accept=[g for g in keep if data[g]["label"]=="harmful"],
               false_reject=[g for g,r in data.items() if g not in keep and r["label"]=="improved"])
    for name in ["standard","stress"]:
        total = sum(r["paired"][name]["n"] for r in data.values())
        change = {k:sum(data[g]["paired"][name][k] for g in keep)
                  for k in ["gains","losses","net","score"]}
        out[name] = dict(n=total,points=change["score"]/total if total else None,**change)
    return out


def report(data):
    counts = Counter(r["label"] for r in data.values())
    totals = {}
    for name in ("active","random","top","rest"):
        section = "paired" if name in ARM else "strata"
        totals[name] = {k:sum(r[section][name][k] for r in data.values())
                        for k in ("n","gains","losses","net","score","score_down","score_up")}
    return dict(labels={t:counts[t] for t in ("improved","harmful","unclear")},
                brier={m:mean(r["brier"][m] for r in data.values()) if data else None for m in METHODS},
                choices={k:decision(data,k) for k in RULES},totals=totals,
                hit=[g for g,r in data.items() if r["hit"]])


def analyze(full=False):
    jobs,times = audit()
    if full:
        run(jobs,True)
    data = {g:study(j,key,g) for j in load(MAP) for key,g in local(j).items()}
    counts = Counter(r["status"] for job in jobs for r in rows(*job))
    require(sum(counts.values())==4200+len(data)*520+(2+len(data))*3300,"budget")
    train = {g:measure(paired_rows(*both(g,"train"))) for g in CODES}
    split = dict(all=data,historical={g:r for g,r in data.items() if int(g[1:])<=5},
                 variants={g:r for g,r in data.items() if int(g[1:])>5})
    return dict(primary=compare(data),status=dict(counts),seconds=times,train=train,
                subsets={k:report(d) for k,d in split.items()},studies=data)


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
