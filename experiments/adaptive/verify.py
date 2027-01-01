"""Verify sealed T36 decisions, rebuild the paired summary, optionally replay everything."""
import argparse
from collections import Counter
import importlib.util
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stages import study
from host import (ROOT,BASE,REPO,load,save,sha,receipt,files,draw,previous,run,casefile,
                  cases,rows,output,check,policy,brief)
from revise import progress,flag,compare,summary
from build import compose,inference,diff
from diagnose import stats

SPLITS = {p.stem for p in (ROOT/"cases").glob("*.json")}
REPORT = ROOT/"summary.json"
PACK = REPO/".agents/skills/play-delta-water-pacts"


def audit():
    for p in (ROOT/"receipts").glob("*.json"):
        receipt(p.stem)
    draw()
    seq = ["start","cases-train","train-g0","plan-v0","probe","v0","train-v0"]
    for i in range(1,6):
        parent,stop = progress(i-1)
        name = "v"+str(i)
        check(not stop and load(flag(i))==dict(parent=parent,promoted=compare(i,parent)),"promotion")
        seq.append("plan-"+name)
        if i==2:
            seq.append("train-preview")
        seq += [name,"train-"+name,"cases-confirm"+str(i),f"confirm{i}-"+parent,
                f"confirm{i}-"+name,"decision-"+name]
    seq += ["rules","shortlist","launcher","cases-valid","valid-g0","valid-v0","valid-v3",
            "freeze","cases-blind","blind-g0","blind-v0","delivery","diagnosis","package",
            "cases-offline","offline","replays"]
    times = [receipt(k) for k in seq]
    check(all(a<b for a,b in zip(times,times[1:])),"sequence")
    check(study.shortlist()==load(study.SHORT) and study.selection()==load(study.FREEZE),"selection")
    check(study.deliver()==load(study.DELIVERY),"release")
    check(sha(policy(study.deliver()["release"]))==sha(PACK/"scripts/policy.py"),"deployed version")
    check(compose()==policy("v0").read_text(),"V0 composition")
    inference(compose())
    check(study.ablation()==policy("rules").read_text(),"ablation")
    for i in range(6):
        name = "v"+str(i)
        parent = progress(i-1)[0] if i else "g0"
        check(diff(parent,name,policy(name).read_text())==(ROOT/name/"changes.patch").read_text(),"patch")
        if i in (1,3,4,5):
            spec = importlib.util.spec_from_file_location("variant"+str(i),ROOT/name/"create.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            check(module.transform(policy(parent).read_text())==policy(name).read_text(),"revision")
    check(len(SPLITS)==9,"split count")
    for group in SPLITS:
        doc = load(casefile(group))
        key = {"train":"start","valid":"shortlist","blind":"freeze","offline":"package"}.get(group,"v"+group[7:])
        check(receipt(key)<doc["time"]<receipt("cases-"+group),"draw order")
    for label,mode in [("natural","stress"),("explicit","standard")]:
        a = load(ROOT/"offline"/(label+".json"))
        b = load(ROOT/"offline"/mode/"evidence.json")
        check(a["mode"]==mode and a["records"]==b["records"],"forward invocation")
        for x,r in zip(a["episodes"]["results"],b["records"],strict=True):
            check(x["trace"]==r["trace"] and x["score"]==r["score"],"CLI compare")
    return {k:(receipt(k)-times[0])/1e9 for k in seq}


def phases():
    d = {"train":["g0"]+["v"+str(i) for i in range(6)]}
    for i in range(1,6):
        d["confirm"+str(i)] = [progress(i-1)[0],"v"+str(i)]
    d["valid"] = study.shortlist()
    d["blind"] = study.selection()["blind"]
    return d


def report():
    seconds = audit()
    runs,changes,status = {},{},Counter()
    elapsed = 0.
    for group,names in phases().items():
        runs[group],changes[group] = {},{}
        for v in names:
            doc = load(output(group,v))
            check(receipt("cases-"+group)<doc["time"]<receipt(group+"-"+v),group)
            data = rows(group,v)
            for r,g in zip(data,cases(group),strict=True):
                check(r["variant"]==g[0] and r["steps"]==len(r["us"]),"order")
                status[r["status"]]+=1
                elapsed+=r["seconds"]
            runs[group][v] = summary(data)
            if v!=names[0]:
                base = load(flag(int(v[1:])))["parent"] if group=="train" and v!="v0" else names[0]
                changes[group][v] = dict(base=base,paired=study.compare_runs(rows(group,base),data,group=="blind"))
    check(sum(status.values())==2500,"budget")
    blind = load(ROOT/"bounds.json")
    model = load(PACK/"manifest.json")["weights"]
    materials = dict(parameters=model["parameters"],literal_bytes=model["bytes"],
                     skill_bytes=sum(p.stat().st_size for p in files(PACK)),
                     g0_bytes=sum(p.stat().st_size for p in files(BASE)),
                     policy_bytes=policy("v0").stat().st_size)
    check(materials["skill_bytes"]<=524288 and model["parameters"]==1408,"deployment budget")
    histories = previous()
    return dict(versions=study.selection(),release=study.deliver(),runs=runs,changes=changes,
                status=dict(status),aggregate_seconds=elapsed,seconds=seconds,
                distinct={k:len(cases(k)) for k in sorted(SPLITS)},excluded=list(map(len,histories)),
                diagnostic=stats(blind),materials=materials)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--full",action="store_true",help="also retrain, compare every trajectory and test offline")
    args = parser.parse_args()
    data = report()
    if args.record:
        save(REPORT,data)
    check(data==load(REPORT),"summary")
    print(data["release"],data["status"],data["materials"],flush=True)
    if args.full:
        for cmd in [["learn.py"],["v2/learn.py"],["v2/create.py"],["probe.py"],["test_masks.py","-v"],["test_adaptive.py","-v"],
                    ["diagnose.py"],["replays.py"],["accept.py"]]:
            subprocess.run([sys.executable,"-ISB",ROOT/cmd[0],*cmd[1:]],check=True)
        for group,names in phases().items():
            run(group,names,verify=True)
        print("Full T36 reproduction passed")


if __name__=="__main__":
    main()
