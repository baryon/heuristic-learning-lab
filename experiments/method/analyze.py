"""Reconstruct the full six runs, including discarded attempts and diagnostics."""
import argparse
import contextlib
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import difflib
import io
from itertools import repeat
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import (ROOT,IDS,ARMS,TASKS,ARCH,STUDIES,LOCK,Study,load,locked,policy,lab,sha,
                       check_package,package,task_files,require,episode,evidence,read_rows,paired,
                       describe,ranking,obj)


def receipt(stage):
    return load(ROOT/"receipts"/(stage+".json"))


def ordered(*stages):
    t = [receipt(k)["time"] for k in stages]
    require(LOCK["time"]<t[0] and all(a<b for a,b in zip(t,t[1:])),"bad chronology")


def outcomes(g,split,v):
    saved = STUDIES/g/"results"/f"{split}.{v}.csv"
    if saved.is_file():
        return read_rows(saved)
    return load(ARCH/g/v/(split+".json"))["rows"]


def detail(a,b):
    return dict(**paired(a,b),score=ranking(b)[1]-ranking(a)[1],
                traces=sum(x["trace"]!=y["trace"] for x,y in zip(a,b,strict=True)))


def audit(g,full):
    i = g[0]
    root = STUDIES/g
    require(lab.archive_hashes(root)==load(root/"archive.json"),"archive")
    s = Study(root,verify=True,rerun=full)
    require(s.plan["sizes"]==LOCK["sizes"] and s.plan["rounds"]==2,"budget")
    with contextlib.redirect_stdout(io.StringIO()):
        s.finish()
    require(len(s.used)==sum(LOCK["sizes"].values())+(LOCK["rounds"]-1)*LOCK["sizes"]["confirm"] and receipt("task-"+i)["example"] not in s.used,"draw")
    for split,pairs in s.cases.items():
        path = f"cases/{split}.json"
        require(sha(root/path)==sha(STUDIES/(i+"G0")/path),"paired cases")
        if split in ("test","stress"):
            drawn = datetime.fromisoformat(load(root/path)["drawn"]).timestamp()
            require(int(receipt("selection")["time"]/1e9)<=drawn,"early holdout")
        variant = "stress" if split=="stress" else "standard"
        require(all(s.judge().make(seed,variant).case_id==ident for seed,ident in pairs),"case identity")
    for v in ("v0","base"):
        require(policy(ARCH/i/(v+".py"))==s.policy(v).read_bytes(),"initial source")
    ordered("task-"+i,"initial-"+i,f"packet-{g}-1",f"proposal-{g}-1",f"candidate-{g}-1",
            f"compare-{g}-1",f"packet-{g}-2",f"proposal-{g}-2",f"candidate-{g}-2",
            f"compare-{g}-2",f"reflection-{g}-2","selection","finished")
    ordered(f"compare-{g}-1",f"reflection-{g}-1",f"proposal-{g}-2")
    rounds = []
    for n in (1,2):
        folder = ARCH/g/str(n)
        p = load(s.proposal(n))
        before = s.policy(p["parent"]).read_text().splitlines(True)
        after = policy(folder/"candidate.py")
        require(after==s.policy(f"v{n}").read_bytes(),"candidate source")
        diff = difflib.unified_diff(before,after.decode().splitlines(True),"parent.py","candidate.py")
        require("".join(diff)==(folder/"changes.patch").read_text(),"diff")
        if g.endswith("1"):
            diagnosis = evidence.audit(s,folder,n)
        else:
            evidence.brief(s,folder,n,verify=True)
            require(p["hypothesis"]==(folder/"proposal.md").read_text(),"proposal")
            require(evidence.review(s,folder,n,False)==load(folder/"review.json"),"review")
            diagnosis = None
        decision = load(s.decision(n))
        rounds.append(dict(parent=p["parent"],selected=decision["selected"],diagnosis=diagnosis,
                           train=evidence.observed(*evidence.comparisons(s,n)),
                           confirm=evidence.observed(*evidence.comparisons(s,n,f"confirm-{n}")),
                           bytes=len(after),submission_seconds=round((receipt(f"candidate-{g}-{n}")["time"]
                                             -receipt(f"proposal-{g}-{n}")["time"])/1e9,3)))

    version = load(root/"freeze.json")["selected"]
    meta = check_package(package(g))
    require(version==meta["version"]==receipt("selection")["choices"][g],"selected source")
    require(sha(package(g)/"scripts/policy.py")==sha(s.policy(version)),"export bytes")
    require(meta["task"]==task_files(TASKS/i),"task contract")
    for name in lab.RUNTIME:
        require(sha(package(g)/"scripts"/name)==s.plan["core"][name],"runtime")
    costs = {f.stem:{k:v for k,v in load(f).items() if k in ("seconds","p50_us","p95_us")}
             for f in sorted((root/"results").glob("*.json"))}
    for v in ("v1","v2"):
        if version==v:
            continue
        for split in ("test","stress"):
            saved = load(ARCH/g/v/(split+".json"))
            costs[split+"."+v] = dict(seconds=saved["seconds"])
            require(saved["policy"]==sha(s.policy(v)),"discarded policy")
            require([[r["seed"],r["case"]] for r in saved["rows"]]==s.cases[split],"discarded cases")
            if full:
                for expected in saved["rows"]:
                    row,_ = episode(s.judge(),s.policy(v),expected["seed"],
                                    "stress" if split=="stress" else "standard")
                    row["mode"] = expected["mode"]
                    require(expected==row,"discarded trajectory")
    clean = {}
    for v in ("standard","stress"):
        folder = ROOT/"offline"/g/v
        result = load(folder/"result.json")
        rows = load(folder/"episodes.json")["results"]
        require(len(rows)==10 and ranking(rows)==[result["wins"],result["score"]],"clean results")
        require(sum(r["steps"] for r in rows)==result["actions"],"action count")
        require(all(r["status"] in ("won","lost") and r["mode"]=="seccomp" for r in rows),"clean runtime")
        clean[v] = {k:result[k] for k in ("actions","wins","score","seconds")}
    return dict(selected=version,rounds=rounds,validation=load(root/"freeze.json"),clean=clean,
                elapsed=sum(item["seconds"] for item in costs.values()),costs=costs,
                runs=sum(len(read_rows(f)) for f in (root/"results").glob("*.csv"))+
                     sum(len(load(f)["rows"]) for f in (ARCH/g).glob("v*/*.json")))


def interval(samples):
    rng = Random(3101)
    mean = lambda x:sum(x)/len(x)
    draws = sorted(mean([mean(rng.choices(d,k=len(d))) for d in samples]) for _ in range(10000))
    return dict(delta=mean([mean(d) for d in samples]),low=draws[249],high=draws[9749])


def compare(studies,split):
    tasks = {}
    pairs = []
    for i in IDS:
        a,b = i+"G0",i+"G1"
        data = {v:outcomes(a,split,v) for v in ("base","v0")}
        for v in data:
            require(data[v]==outcomes(b,split,v),"shared initial")
        for g in (a,b):
            data[g[1:]] = outcomes(g,split,studies[g]["selected"])
            for v in ("v1","v2"):
                data[g[1:]+"."+v] = outcomes(g,split,v)
        for rows in data.values():
            require(all(0<=r["score"]<=100 for r in rows),"score range")
        comparisons = {k+"-A":detail(data["v0"],data[k]) for k in data if k not in ("base","v0")}
        comparisons["G1-G0"] = detail(data["G0"],data["G1"])
        tasks[i] = dict(name=load(TASKS/i/"task.json")["title"],pairs=comparisons,
                        outcomes={k:describe(rows) for k,rows in data.items()})
        pairs.append([(int(y["status"]=="won")-int(x["status"]=="won"),y["score"]-x["score"])
                      for x,y in zip(data["G0"],data["G1"],strict=True)])
    return dict(tasks=tasks,win=interval([[w for w,_ in d] for d in pairs]),
                score=interval([[s for _,s in d] for d in pairs]))

def report(full=False):
    locked()
    for f in (ROOT/"receipts").glob("*.json"):
        for name,digest in load(f)["files"].items():
            require(sha(ROOT/name)==digest,name)
    for i in IDS:
        for name in ("brief.json","frames.json"):
            require(sha(ARCH/(i+"G0")/"1"/name)==sha(ARCH/(i+"G1")/"1"/name),"round 1 parity")
    with ProcessPoolExecutor(max_workers=len(ARMS)) as pool:
        studies = dict(zip(ARMS,pool.map(audit,ARMS,repeat(full)),strict=True))
    return dict(studies=studies,test=compare(studies,"test"),stress=compare(studies,"stress"),
                runs=sum(s["runs"] for s in studies.values()),
                elapsed=sum(s["elapsed"] for s in studies.values()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full",action="store_true")
    cli.add_argument("--record",action="store_true")
    args = cli.parse_args()
    data = report(args.full)
    if args.record:
        obj(ROOT/"summary.json",data)
    require(load(ROOT/"summary.json")==data,"report")
    print("Records",data["runs"],"seconds",round(data["elapsed"],3))
    for k in ("test","stress"):
        print(k,data[k]["win"],data[k]["score"])
        for t in data[k]["tasks"].values():
            print(t["name"],{v:r["wins"] for v,r in t["outcomes"].items()},t["pairs"]["G1-G0"])
