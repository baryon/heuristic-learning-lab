"""Finite population mean squared error and independent selection outcomes for T35."""
import argparse
from collections import Counter
from fractions import Fraction
from math import sqrt
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from census import (ROOT,T34,IDS,CODES,KEYS,POOLS,GROUPS,RECORD,ARMS,cells,source,load,require,obj,
                    draws,results,samplefile,casefile,rows,paired_rows,draw,samples,run,feedback,
                    locked,seal,plans,mapping,identity,ranks)
from correction import analysis_time
from design import PARENTS,LOCK,material,validate,verdict
from trial import stats

METHODS = (*ARMS,"oracle")
RULES = (*ARMS,"designer","always","never")


def audit(full=False):
    locked()
    start = load(LOCK)["time"]
    sampling = seal("sampling",[ROOT/"census.py"],True)
    pilot = seal("draw-pilot",draws(POOLS[:1]),True)
    sent = seal("done-pilot",results(POOLS[:1]),True)
    analysis = analysis_time()
    final = seal("draw-final",draws(KEYS[1:]),True)
    end = seal("done-final",results(KEYS[1:]),True)
    require(start<sampling<pilot<sent<analysis<final<end,"phase order")
    draw(KEYS,True)
    for i in IDS:
        for k in KEYS:
            t = load(casefile(i,k))["time"]
            require(sampling<t<pilot if k==POOLS[0] else analysis<t<final,"draw timing")
    for j in GROUPS:
        d = RECORD/j
        a = seal("plan"+j,plans(j),True)
        b = seal("sample"+j,[d/"sample.json"],True)
        c = seal("decision"+j,[d/"verdict.json"],True)
        require(start<a<sampling and sent<b<c<analysis,"blind review order")
        plan = load(d/"plan.json")
        choices = load(d/"verdict.json")
        require(set(plan)==set(choices)==set(mapping(j)),"assignment")
        for key in plan:
            validate(plan[key])
            verdict(choices[key])
        require(load(d/"sample.json")==feedback(j),"changed feedback")
    samples(POOLS,True)
    if full:
        run(KEYS,True)
    return dict(total=(end-start)/1e9,planning=(sampling-start)/1e9,decision=(analysis-sent)/1e9,
                evaluation=sum(load(f)["seconds"] for f in results(KEYS)))


def population(pairs):
    item = stats(pairs)
    n = len(pairs)
    # y is -1, 0 or 1. Sum of squared outcomes is the number of changed wins.
    item["variance"] = (item["gains"]+item["losses"]-item["net"]**2/n)/(n-1)
    return item


def moments(layers,take,naive=False):
    size = sum(s["n"] for s in layers)
    truth = sum(s["net"] for s in layers)/size
    weights = [v/sum(take) for v in take] if naive else [s["n"]/size for s in layers]
    expectation = variance = 0.
    for s,n,w in zip(layers,take,weights,strict=True):
        require(0<n<=s["n"],"sample size")
        expectation += w*s["net"]/s["n"]
        variance += w*w*s["variance"]*(1/n-1/s["n"])
    bias = expectation-truth if naive else 0.
    return dict(bias=bias,var=variance,mse=variance+bias*bias)


def optimal(layers,budget):
    # The reduction from one more draw decreases with the current allocation.
    # A common factor 1/N² may be omitted when comparing those reductions.
    take = [5]*len(layers)
    require(sum(take)<=budget<=sum(s["n"] for s in layers),"oracle budget")
    for _ in range(budget-sum(take)):
        j = max((k for k,s in enumerate(layers) if take[k]<s["n"]),
                key=lambda k:layers[k]["n"]**2*layers[k]["variance"]/(take[k]*(take[k]+1)))
        take[j] += 1
    return take


def estimate(values,indices,weights):
    # Exact comparisons: an estimated tie in wins must go to the score tiebreak.
    def value(col):
        return sum(Fraction(w*sum(values[i][col] for i in ix),len(ix)*sum(weights))
                   for ix,w in zip(indices,weights,strict=True))
    win,score = value(0),value(1)
    return dict(win=float(win),score=float(score),adopt=(win,score)>(0,0))


def pool(g,k):
    pairs = paired_rows(rows(g[0]+"A",k),rows(g,k))
    truth = population(pairs)
    indices = load(samplefile(g,k))
    layers = [population([pairs[i] for i in ix]) for ix in indices["layers"]]
    size = [s["n"] for s in layers]
    take = [c["take"] for c in cells(g)]
    n = sum(take)
    oracle = optimal(layers,n)
    draws_by_arm = {arm:estimate(pairs,indices["weighted" if arm=="naive" else arm],
                                [n] if arm in ("uniform","top") else take if arm=="naive" else size)
                    for arm in ARMS}
    bias = draws_by_arm["top"]["win"]-truth["net"]/truth["n"]
    risk = dict(uniform=moments([truth],[n]),weighted=moments(layers,take),
                proportional=moments(layers,[m//5 for m in size]),naive=moments(layers,take,True),
                oracle=moments(layers,oracle),top=dict(bias=bias,var=0.,mse=bias*bias))
    for arm in ("weighted","proportional"):
        require(risk["oracle"]["mse"]<=risk[arm]["mse"]+1e-14,"oracle")
    return dict(truth=truth,layers=layers,oracle=oracle,risk=risk,draws=draws_by_arm,
                distinct=indices["distinct"])


def study(g):
    j,key = identity(g)
    doc = RECORD/j
    pools = {k:pool(g,k) for k in POOLS}
    verdict = load(doc/"verdict.json")[key]
    first = pools[POOLS[0]]
    estimates = {a:row["win"] for a,row in first["draws"].items()}
    estimates["designer"] = verdict["estimate"]
    choices = {a:row["adopt"] for a,row in first["draws"].items()}
    choices.update(designer=verdict["adopt"],always=True,never=False)
    check = abs(verdict["weighted"]-estimates["weighted"])
    external = [r for k in POOLS[1:] for r in paired_rows(rows(g[0]+"A",k),rows(g,k))]
    standard = stats(external)
    stress = stats(paired_rows(rows(g[0]+"A","stress"),rows(g,"stress")))
    label = "improved" if standard["better"] else "tie" if standard["equal"] else "harmful"
    return dict(panel=j,key=key,source=str(source(g).relative_to(ROOT.parent)),pools=pools,
                plan=cells(g),estimates=estimates,manual_delta=check,choices=choices,label=label,
                standard=standard,stress=stress)


def selection(data,rule):
    picks = [g for g,r in data.items() if r["choices"][rule]]
    out = dict(picked=picks,false_accept=[g for g in picks if data[g]["label"]=="harmful"],
               false_reject=[g for g,r in data.items() if g not in picks and r["label"]=="improved"])
    for k in ["standard","stress"]:
        n = sum(r[k]["n"] for r in data.values())
        change = {m:sum(data[g][k][m] for g in picks) for m in ["gains","losses","net","score"]}
        out[k] = dict(n=n,points=change["score"]/n,**change)
    return out


def summarize(data):
    pools = [p for r in data.values() for p in r["pools"].values()]
    method = {}
    for arm in METHODS:
        values = [p["risk"][arm] for p in pools]
        method[arm] = dict(rmse=100*sqrt(mean(s["mse"] for s in values)),
                           rms_bias=100*sqrt(mean(s["bias"]**2 for s in values)),
                           rms_sd=100*sqrt(mean(s["var"] for s in values)),
                           bias=100*mean(s["bias"] for s in values))
    once = {}
    for arm in (*ARMS,"designer"):
        error = [100*(r["estimates"][arm]-r["pools"]["pool0"]["truth"]["net"]/650)
                 for r in data.values()]
        once[arm] = dict(rmse=sqrt(mean(e**2 for e in error)),mae=mean(abs(e) for e in error))
    better = [g for g,r in data.items() if mean(p["risk"]["weighted"]["mse"]-p["risk"]["uniform"]["mse"]
                                               for p in r["pools"].values()) < -1e-14]
    return dict(risk=method,delta=method["weighted"]["rmse"]-method["uniform"]["rmse"],
                better=better,pilot=once,labels=dict(Counter(r["label"] for r in data.values())),
                choices={a:selection(data,a) for a in RULES})


def analyze(full=False):
    times = audit(full)
    studies = {g:study(g) for g in CODES}
    status = Counter(r["status"] for g in PARENTS+CODES for k in KEYS for r in rows(g,k))
    require(sum(status.values())==(len(CODES)+len(PARENTS))*(5*650+300),"episode count")
    subsets = dict(all=CODES,water=[g for g in CODES if g[0]=="1"],prism=[g for g in CODES if g[0]=="3"],
                   historical=[g for g in CODES if int(g[1:])<=5],variants=[g for g in CODES if int(g[1:])>5])
    return dict(status=dict(status),seconds=times,studies=studies,
                subsets={k:summarize({g:studies[g] for g in codes}) for k,codes in subsets.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--full",action="store_true")
    args = cli.parse_args()
    doc = analyze(args.full)
    out = ROOT/"summary.json"
    if args.record:
        obj(out,doc)
    require(load(out)==doc,"summary changed")
    print(doc["status"],doc["seconds"])
    for k,d in doc["subsets"].items():
        print(k,d["delta"],d["better"],d["labels"])
