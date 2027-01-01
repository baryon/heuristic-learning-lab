"""Recompute advancement, paired intervals and gaps to certified optima."""
from pathlib import Path
import argparse
import importlib.util
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,REPO,RECORD,TASK,files,load,obj,seal,sha,check,frozen
from evaluate import cases,draw,source,rows,summary,out,evaluate,casefile
from develop import decision,progress,active,choice,audit_candidate
from start import ASSIGN,ARMS
from select_versions import SHORT,FROZEN,DELIVERY,last,shortlist,combine,select,release

spec = importlib.util.spec_from_file_location("paired",ROOT.parent/"adaptive/metrics.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
paired = m.compare_runs
REPORT = ROOT/"summary.json"


def phases():
    d = {"train":["base"]}
    for n in range(max(map(last,ARMS))+1):
        participants = active(n)
        d["train"].extend(a+"v"+str(n) for a in participants)
        if n:
            d["confirm"+str(n)] = [v for a in participants for v in (progress(a,n-1)[0],a+"v"+str(n))]
    d["valid"] = combine(shortlist())
    d["blind"] = select()["blind"]
    return d


def audit():
    frozen()
    for f in (ROOT/"receipts").glob("*.json"):
        seal(f.stem)
    draw()
    check(load(SHORT)==shortlist() and load(FROZEN)==select() and load(DELIVERY)==release(),"selection")
    check(sorted(load(ASSIGN).values())==["adaptive","code"],"assignment")
    seq = ["origin","task","cases-train","train-base"]
    for n in range(max(map(last,ARMS))+1):
        arms = active(n)
        for a in arms:
            check(choice(a,n)==load(decision(a,n)),"decision")
            audit_candidate(a,n)
        seq.extend("plan-"+a+str(n) for a in arms)
        seq.extend("source-"+a+str(n) for a in arms)
        seq.append("pair-"+str(n))
        seq.extend("train-"+a+"v"+str(n) for a in arms)
        if n:
            g = "confirm"+str(n)
            seq += ["cases-"+g]+[g+"-"+v for v in phases()[g]]
        seq.extend("decision-"+a+str(n) for a in arms)
    seq += ["shortlist","cases-valid"]+["valid-"+v for v in phases()["valid"]]
    seq += ["freeze","cases-blind"]+["blind-"+v for v in phases()["blind"]]+["delivery"]
    seq += ["packages","cases-offline","offline"]
    times = [seal(k) for k in seq]
    check(all(a<b for a,b in zip(times,times[1:])),"receipt order")
    for group,names in phases().items():
        for name in names:
            start = load(out(group,name))["time"]
            check(seal("cases-"+group)<start<seal(group+"-"+name),"runtime order")
            for r,(v,s,c) in zip(rows(group,name),cases(group),strict=True):
                check(r["variant"]==v and r["steps"]==len(r["us"]),"mode")
    for g in [*phases(),"offline"]:
        prior = {"train":"task","valid":"shortlist","blind":"freeze","offline":"packages"}
        t = load(casefile(g))["time"]
        check(seal(prior.get(g,"pair-"+g[-1]))<t<seal("cases-"+g),"draw order")
    return {k:(seal(k)-times[0])/1e9 for k in seq}


def gap(data,upper,mode):
    pairs = [(r,u) for r,u in zip(data,upper,strict=True) if r["variant"]==mode]
    return dict(n=len(pairs),possible=sum(u["maximum"]>=11 for r,u in pairs),
                full=sum(u["maximum"]==12 for r,u in pairs),
                rescued=sum(r["status"]=="won" for r,u in pairs),
                missed=sum(r["status"]!="won" and u["maximum"]>=11 for r,u in pairs),
                optimum=sum(r["score"]==u["maximum"]*100//12 for r,u in pairs),
                gap_points=sum(u["maximum"]*100//12-r["score"] for r,u in pairs))


def result():
    timing = audit()
    assignment = load(ASSIGN)
    adaptive,fixed = sorted(ARMS,key=assignment.get)
    best = select()["selected"]
    delivered = release()
    outcomes,gaps,changes = {},{},{}
    upper = load(ROOT/"maxima.json")
    seconds = 0.
    episodes = steps = faults = 0
    for group,names in phases().items():
        outcomes[group],gaps[group],changes[group] = {},{},{}
        for v in names:
            data = rows(group,v)
            for r,u in zip(data,upper[group],strict=True):
                check(r["score"]<=u["maximum"]*100//12,"bound")
            s = summary(data)
            episodes += len(data)
            seconds += s["seconds"]
            steps += s["steps"]
            faults += s["errors"]
            outcomes[group][v] = s
            gaps[group][v] = {mode:gap(data,upper[group],mode) for mode in ("stress","standard")}
            if group=="train" and v!="base":
                parent = load(decision(v[0],int(v[2:])))["parent"]
                changes[group][v] = dict(parent=parent,metrics=paired(rows(group,parent),data))
            elif group.startswith("confirm") and v.endswith(group[-1]):
                parent = load(decision(v[0],int(group[-1])))["parent"]
                changes[group][v] = dict(parent=parent,metrics=paired(rows(group,parent),data))
    comparisons = {}
    def pair(label,left,right):
        comparisons[label] = dict(left=left,right=right,metrics=paired(rows("blind",left),rows("blind",right),True))
    pair("primary",best[fixed],best[adaptive])
    pair("released",delivered[fixed],delivered[adaptive])
    for a in ARMS:
        pair(a+"-base","base",best[a])
        pair(a+"-first",a+"v0",best[a])
        pair(a+"-first-base","base",a+"v0")
        pair(a+"-release-base","base",delivered[a])
    return dict(assignment=assignment,selected=best,released=delivered,timing=timing,runs=outcomes,gaps=gaps,
                changes=changes,comparisons=comparisons,episodes=episodes,seconds=seconds,steps=steps,faults=faults)

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--full",action="store_true")
    args = cli.parse_args()
    doc = result()
    if args.record:
        obj(REPORT,doc)
    check(load(REPORT)==doc,"report changed")
    print(doc["episodes"],doc["steps"],doc["faults"],doc["comparisons"]["primary"])
    print(doc["gaps"]["blind"])
    if args.full:
        import subprocess
        for group,names in phases().items():
            evaluate(group,names,True)
        for program in ("certificate.py","deploy.py","test_study.py","viewer.py","performance.py"):
            subprocess.run([sys.executable,"-ISB",ROOT/program],check=True)
        print("T37 full replay passed")


if __name__=="__main__":
    main()
