"""Count the randomized assignment, not selected tool users or frames."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import KEYS,read,dossier,trigger,runtime,accounts,actions
from confirm import OUT,job,rgb,unpack


def decisions():
    mapping={}
    for k in KEYS:
        order=read(HERE/f"review/{k}.json")
        if order:
            verdicts=read(HERE/f"review/{k}-decisions.json")
            for alias,n in order.items():
                mapping[n]=dict(alias=alias,**verdicts[alias])
    return mapping


def trial(name,arm,d,g,verdict,unseen,branches):
    records=sorted(d.get("ledger.json",{}).values(),key=lambda v:v["sequence"])
    cases=[r for r in records if r["charge"]==2]
    dev=[r for r in cases if r["state"]=="done"]
    tries=[r for r in records if r["charge"]==1]
    resumed=[r for r in tries if r["state"]=="done"]
    successful=[r for r in resumed if r["b"]["row"]["status"]=="won"]
    hits=[r for r in dev if trigger(r)]
    calls=[v for k,v in sorted(d.items()) if k.startswith("call-")]
    start=calls[0]["time"]
    claim=d.get("receipt.json",{}).get("body",{}).get("claim")
    claim_id=claim.get("id") if type(claim) is dict else None
    b=[r for r in branches if r["name"]==name]
    assert len(hits)==len(b)
    selected=next((r for r in b if r["id"]==claim_id),None)
    used=[r for r in resumed if r["body"]["source"]==claim_id]
    return dict(arm=arm,entries=len(calls),seconds=round(calls[-1]["end"]-start,2),
        charged=sum(r["charge"] for r in records),pairs=len(cases),legal=len(dev),
        outcomes=dict(Counter(r["a"]["row"]["status"][0]+r["b"]["row"]["status"][0] for r in dev)),
        episodes=sum(q in r for q in "ab" for r in records),
        steps=sum(len(r[q]["tape"]) for q in "ab" for r in records if q in r),
        triggers=len(hits),first_id=hits[0]["body"]["id"] if hits else None,
        first_sec=round(hits[0]["end"]-start,2) if hits else None,
        unsolvable=sum(not r["solvable"] for r in b),single=sum(bool(r["steps"]) for r in b),
        attempts=len(tries),resumed=len(resumed),rescued=len(successful),
        rescued_inputs=len({v["body"]["source"] for v in successful}),
        tested_claim=len(used),tested_point=sum(v["body"]["t"]==claim["t"] for v in used),
        successful_point=sum(v["body"]["t"]==claim["t"] and v["b"]["row"]["status"]=="won" for v in used),
        possible_at_point=(claim["t"] in selected["steps"]) if selected and "t" in claim else None,
        claimed=int(claim is not None),claim_id=claim_id,gate=g["state"],numeric=int(g["numeric"]),
        stable=int(verdict.get("status")=="stable"),excluded=int(verdict.get("status")=="stable" and not unseen),
        confirmed=None if g["state"]=="missing" else int(verdict.get("status")=="stable" and unseen),review=verdict)


def contrast(rows):
    missing=[n for n,r in rows.items() if r["confirmed"] is None]
    if not missing:
        return complete(rows)
    bounds=[]
    for values in product((0,1),repeat=len(missing)):
        filled={n:dict(r) for n,r in rows.items()}
        for n,i in zip(missing,values):
            filled[n]["confirmed"]=i
        stats=complete(filled)
        stats.update(assigned=dict(zip(missing,values)))
        bounds.append(stats)
    observed=[]
    for k in KEYS:
        for j in (0,2):
            values={rows[k+str(i)]["arm"]:rows[k+str(i)]["confirmed"] for i in (j,j+1)}
            if None not in values.values():
                observed.append(values["C"]-values["B"])
    means=[r["mean"] for r in bounds]
    return dict(missing=len(missing),missing_bounds=[min(means),max(means)],scenarios=bounds,
                complete_pairs=len(observed),complete_differences=observed,complete_mean=mean(observed) if observed else None)


def complete(rows):
    by_task={}
    differences=[]
    for k in KEYS:
        pair=[]
        for j in (0,2):
            values={rows[k+str(i)]["arm"]:rows[k+str(i)]["confirmed"] for i in (j,j+1)}
            pair.append(values["C"]-values["B"])
        differences.extend(pair)
        by_task[k]=dict(pairs=pair,mean=mean(pair))
    center=mean(differences)
    perm=[sum(x*y for x,y in zip(differences,s)) for s in product((-1,1),repeat=len(differences))]
    p=sum(abs(x)>=abs(sum(differences)) for x in perm)/len(perm)
    drop={k:mean(v["mean"] for other,v in by_task.items() if other!=k) for k in KEYS}
    return dict(task=by_task,mean=center,leave_one_task_out=drop,
        missing=0,missing_bounds=[center,center],null_sums=dict(sorted(Counter(perm).items())),
        two_sided=p,permutations=len(perm))


def counts(rows):
    fields="charged pairs legal episodes steps triggers unsolvable single attempts resumed rescued rescued_inputs tested_claim tested_point successful_point claimed numeric stable excluded confirmed".split()
    return {a:dict(**{f:sum(v[f] for v in rows.values() if v["arm"]==a and v[f] is not None) for f in fields},
        seconds=round(sum(v["seconds"] for v in rows.values() if v["arm"]==a),2),
        missing=sum(v["confirmed"] is None for v in rows.values() if v["arm"]==a),
        users=sum(v["resumed"]>0 for v in rows.values() if v["arm"]==a)) for a in "BC"}


def analysis():
    ver=decisions()
    rows={}
    exclusion=read(HERE/"exclusions.json")
    sample=read(OUT/"sample.json")
    gates=read(OUT/"gates.json")
    branches=read(HERE/"probe.json")["rows"]
    pools={k:Counter() for k in KEYS}
    layers={k:{layer:Counter() for layer in "OFHX"} for k in KEYS}
    sets=defaultdict(set)
    previous=defaultdict(set)
    distinct={}
    for n,arm in accounts().items():
        k=n[0]
        verdict=ver.get(n,{})
        d=dossier(n)
        fresh=verdict.get("mechanism") not in exclusion[k]
        rows[n]=trial(n,arm,d,gates[n],verdict,fresh,branches)
        for item in d["ledger.json"].values():
            if item["state"]!="done" or item["charge"]!=2:
                continue
            for q in "ab":
                previous[k].add(tuple(actions(item[q])))
                sets[k].add(rgb(item[q]))
        pools[k].update(sample[n].get("pool",{}))
    dev={k:dict(rgb=len(sets[k]),actions=len(previous[k])) for k in KEYS}
    costs=Counter()
    for n,v in sample.items():
        k=n[0]
        if v["state"]!="valid":
            continue
        for row in unpack(OUT/f"{n}-pool.json.gz"):
            if "probe" in row:
                costs["screen_runs"]+=1
                costs["screen_actions"]+=len(row["probe"]["prefix"])
        detail=[]
        for j,row in enumerate(gates[n]["pairs"]):
            layer=layers[k][row["layer"]]
            costs["confirmation_episodes"]+=8
            costs["confirmation_steps"]+=sum(2*len(job(n,j,q)["tape"]) for q in ("ab","bb","ar","br"))
            layer["n"]+=1
            layer[row["status"]]+=1
            layer["counted"]+=int(j in ver[n]["pairs"])
            p=sample[n]["pairs"][j]["pair"][1]
            states=row["outcomes"]
            layer["".join(s[0] for s in states[:2])]+=1
            for seq in row["actions"]:
                if tuple(seq) not in previous[k]:
                    layer["fresh_decisions"]+=1
                previous[k].add(tuple(seq))
            detail.append(dict(layer=row["layer"],outcomes=states,status=row["status"],
                               counted=j in ver[n]["pairs"],b=p))
        distinct[n]=dict(pairs=detail,failed_side_paths=len(set(tuple(r["actions"][1]) for r in gates[n]["pairs"])))
    return dict(rows=rows,contrast=contrast(rows),totals=counts(rows),pools=pools,layers=layers,
        dev=dev,confirmation=distinct,cost=costs)


if __name__=="__main__":
    path=HERE/"summary.json"
    data=analysis()
    if "--write" in sys.argv:
        runtime.dump(path,data)
    assert read(path)==json.loads(json.dumps(data))
    for n,r in data["rows"].items():
        print(n,r["arm"],*[r[f] for f in "charged pairs legal triggers attempts resumed rescued claimed numeric confirmed".split()],
              r["review"].get("alias"),r["review"].get("mechanism"))
    for f in ("contrast","totals","cost"):
        print(f,data[f])
