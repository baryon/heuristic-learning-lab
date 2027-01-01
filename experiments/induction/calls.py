"""Independent use of installed skills with explicit and title-only requests."""
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from delivery import *


def jobs(label,base=None):
    mode = {"natural":"stress","explicit":"standard"}[label]
    out = []
    for i in REPS:
        record(i+"-delivery")
        seed = next(s for m,s,k in cases(i,"offline") if m==mode)
        for a,d in load(folder(i)/"delivery.json").items():
            if not d["delivered"]:
                continue
            job = dict(project=i+a,task=str(TASK.relative_to(REPO)),title=J.info["title"],
                       episodes=10,variant=mode,seed=str(seed),output="runs/demo")
            if label=="explicit":
                job["skill"] = "$"+NAME
            out.append(job)
            if base:
                project = base/label/job["project"]
                for src in (GEN,CORE,SKILLS/"play-twin-halls",package(i,a)):
                    shutil.copytree(src,project/".agents/skills"/src.name,dirs_exist_ok=True)
                for f in ("judge.py","task.json"):
                    keep(project/job["task"]/f,(TASK/f).read_bytes())
    return out


def inspect_calls(label,base=None):
    parent = ROOT/"invocations"/label
    queue = jobs(label)
    require(load(parent/"jobs.json")==queue,"requests")
    result = {}
    for job in queue:
        area = job["project"]
        i,a = area
        v = load(folder(i)/"delivery.json")[a]["version"]
        m = job["variant"]
        path = parent/(area+".json")
        old = archived(i,a,m)
        if base:
            dest = base/label/area
            require(listing(package(i,a))==listing(dest/".agents/skills"/NAME),"installed bytes")
            run_path = dest/job["output"]
            if (run_path/"episodes.json").exists():
                keep(path,(run_path/"episodes.json").read_bytes())
                records = accepted(lambda:inspect_batch(i,v,run_path,m,False))
                if not records["ok"] or records["data"]!=load(old/"evidence.json")["records"]:
                    obj(parent/(area+".failure.json"),records)
        def strip(d):
            return {**d,"results":[{k:x for k,x in r.items() if k!="latency_us"} for r in d["results"]]}
        if not path.exists():
            result[area] = "absent"
        elif (parent/(area+".failure.json")).exists() or strip(load(path))!=strip(load(old/"episodes.json")):
            result[area] = "mismatch"
        else:
            result[area] = dict(status="matched",mode=m,version=v,steps=sum(r["steps"] for r in load(path)["results"]))
    if base:
        obj(parent/"status.json",result)
    require(result==load(parent/"status.json"),"invocations")
    record("calls-"+label,[parent])
    print(label,sum(isinstance(r,dict) for r in result.values()),"matched of",len(queue))


if __name__=="__main__":
    for label in ("explicit","natural"):
        if len(sys.argv)==1:
            inspect_calls(label)
        elif sys.argv[1]=="prepare":
            where = Path(sys.argv[2])
            queue = jobs(label,where)
            obj(ROOT/"invocations"/label/"jobs.json",queue)
            obj(where/label/"jobs.json",queue)
        elif sys.argv[1]=="record":
            inspect_calls(label,Path(sys.argv[2]))
