"""Prepare clean project catalogs and check fresh invocations against guarded deployment evidence."""
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from delivery import *


def projects(label,work=None):
    mode = dict(explicit="standard",natural="stress")[label]
    jobs = []
    for n in "12":
        for a in ARMS:
            area = n+a
            if work:
                dest = work/label/area
                for helper in (GEN,CORE,SKILLS/"play-twin-halls"):
                    shutil.copytree(helper,dest/".agents/skills"/helper.name,dirs_exist_ok=True)
            for t in "SIP":
                i = t+n
                item = load(root(i)/"delivery.json")[a]
                seed = next(s for m,s,_ in pairs(i,"offline") if m==mode)
                trial = dict(project=area,task=str(taskdir(i).relative_to(REPO)),title=task(i).info["title"],
                             seed=str(seed),folder="runs/"+t,variant=mode,episodes=10)
                if label=="explicit":
                    trial["skill"] = "$"+name(i)
                jobs.append(trial)
                if work and item["destination"]:
                    shutil.copytree(REPO/item["destination"],dest/".agents/skills"/name(i),dirs_exist_ok=True)
                    for f in ("task.json","judge.py"):
                        keep(dest/trial["task"]/f,(taskdir(i)/f).read_bytes())
    return jobs


def inspect_calls(label,work=None):
    responses = {}
    parent = ROOT/"invocations"/label
    jobs = projects(label)
    check(load(parent/"jobs.json")==jobs,"invocation tasks")
    for step in jobs:
        area = step["project"]
        n,a = area
        t = step["folder"][-1]
        i = t+n
        mode = step["variant"]
        delivery = load(root(i)/"delivery.json")[a]
        v = delivery["delivered"]
        primary = load(root(i)/"discovery"/(a+".json")) if v else {}
        path = parent/(i+a+".json")
        if not v:
            responses[i+a] = "delivery_failed"
            continue
        if work:
            project = work/label/area
            expected = REPO/delivery["destination"]
            check(hashes(expected)==hashes(project/".agents/skills"/expected.name),"changed installation")
            current = project/step["folder"]
            if (current/"episodes.json").exists():
                keep(path,(current/"episodes.json").read_bytes())
                probe = accepted(lambda:inspect_batch(i,v,current,mode,False))
                if not probe["ok"]:
                    obj(parent/(i+a+".failure.json"),probe)
        if not path.exists():
            responses[i+a] = "untested" if primary.get("ok") else "not_found"
            continue
        data = load(path)
        archive = a if v==delivery["admitted"] and delivery["offline"]["ok"] else BASE
        old = load(archived(i,archive,mode)/"episodes.json")
        def strip(d):
            return dict(variant=d["variant"],policy=d["policy"],
                        results=[{k:val for k,val in row.items() if k!="latency_us"} for row in d["results"]])
        if (parent/(i+a+".failure.json")).exists() or strip(data)!=strip(old):
            responses[i+a] = "execution_failed"
        else:
            responses[i+a] = dict(status="matched",version=v,mode=mode,steps=sum(r["steps"] for r in data["results"]),
                                  wins=sum(r["status"]=="won" for r in data["results"]))
    if work:
        obj(parent/"status.json",responses)
        receipt("calls-"+label,[parent])
    check(load(parent/"status.json")==responses,"calls")
    print(label,sum(isinstance(v,dict) for v in responses.values()),"matching invocations")


if __name__=="__main__":
    if len(sys.argv)>1:
        command,location = sys.argv[1:3]
        for label in ("natural","explicit"):
            if command=="prepare":
                jobs = projects(label,Path(location))
                obj(ROOT/"invocations"/label/"jobs.json",jobs)
                obj(Path(location)/label/"jobs.json",jobs)
            elif command=="record":
                inspect_calls(label,Path(location))
    else:
        for label in ("natural","explicit"):
            inspect_calls(label)
