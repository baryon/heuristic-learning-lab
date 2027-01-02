"""Paired journal. Only the task owner selects a task or executable."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import base64
import json
import random
import secrets
import sys
import time

HERE=Path(__file__).resolve().parent
SKILL=HERE.parents[1]/".agents/skills"
sys.path[:0]=[str(HERE),str(SKILL/"learn-observable-task/scripts")]
import importlib.util
spec=importlib.util.spec_from_file_location("rgb_runtime",SKILL/"learn-observable-task/scripts/run.py")
runtime=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)
from desk import save,digest,persist,encode,read,signature

N=12
MAX_ID=12


def require(condition,why):
    if not condition:
        raise ValueError(why)


def task(k):
    return HERE/"tasks"/k


def valid_scene(v):
    return type(v) is list and len(v)==10 and all(type(x) is int and 0<=x<=9 for x in v)


def play(k,params,policy="baseline"):
    require(valid_scene(params),"scene")
    folder=task(k)
    module=runtime.load_task(folder)
    # Make a fresh judge and a fresh worker for every episode.
    shim=SimpleNamespace(info=module.info,make=lambda i,v:module.Game(params.copy()))
    tape=[]
    t=time.perf_counter_ns()
    row,latency=runtime.episode(shim,folder/(policy+".py"),0,trace=tape)
    return dict(row=row,tape=tape,wall_us=(time.perf_counter_ns()-t)//1000,step_us=latency)


def validate(m):
    require(set(m)=={"id","a","b","prediction","refute"},"schema")
    require(valid_scene(m['a']) and valid_scene(m['b']),"scene")
    require(sum(u!=v for u,v in zip(m["a"],m["b"]))==1,"not one change")
    for key in ("prediction","refute"):
        require(type(m[key]) is str and 1<=len(m[key].strip())<=800,key)


def result(row):
    r=dict(id=row["body"]["id"],state=row["state"])
    if r["state"]=="done":
        for q in "ab":
            run=row[q]
            r[q]=dict(outcome=run["row"]["status"],trace=run["tape"])
    if r["state"]=="invalid":
        r["reason"]=row["reason"]
    return r


def ledger(base):
    return read(base/"ledger.json") if (base/"ledger.json").exists() else {}


def history(base):
    return encode(sorted([result(v) for v in ledger(base).values()],key=lambda x:x["id"]))


def offer(base,k,m,runner=play):
    if type(m) is not dict or type(m.get("id")) is not int or not 1<=m["id"]<=MAX_ID:
        return {"error":"id"}
    key=str(m["id"])
    data=ledger(base)
    if key in data:
        if data[key]["sha"]!=digest(m):
            return {"error":"conflict"}
        return result(data[key])
    if len(data)>=N or (base/"receipt.json").exists():
        return {"error":"closed"}
    item=data[key]=dict(body=m,sha=digest(m),time=time.time(),charge=1,sequence=len(data)+1,state="charged")
    dest=base/"ledger.json"
    persist(dest,data)
    try:
        validate(m)
    except ValueError as exc:
        item.update(state="invalid",reason=str(exc))
    else:
        for q in "ab":
            item["state"]="started-"+q
            persist(dest,data)
            try:
                item[q]=runner(k,m[q])
            except Exception as exc:
                item.update(state="interrupted",error=repr(exc))
                break
            persist(dest,data)
        else:
            item["state"]="done"
    persist(dest,dict(data,**{key:dict(item,end=time.time())}))
    return result(item)


def trigger(row):
    return row["state"]=="done" and row["a"]["row"]["status"]=="won" and row["b"]["row"]["status"]=="lost"


def process(base,name,commands,open_work):
    if not commands:
        return {}
    require(len(commands)==1,"one command")
    file,raw=next(iter(commands.items()))
    body=json.loads(raw)
    if file=="seal.json":
        receipt=base/"receipt.json"
        if receipt.exists():
            return {"receipt":read(receipt)["sha"]} if read(receipt)["sha"]==digest(body) else {"error":"sealed"}
        # Sign first. Malformed claims remain present for independent audit.
        persist(receipt,dict(body=body,sha=digest(body),time=time.time()))
        return {"receipt":digest(body)}
    require(file=="send.json" and open_work,"submit only")
    require(type(body) is list and 1<=len(body)<=4,"batch")
    return {"batch":[offer(base,name[0],m) for m in body]}


def preflight():
    hashes={}
    frozen={}
    for k in "SM":
        p=task(k)
        for name in ("judge.py","task.json","baseline.py","reference.py","rules.md"):
            hashes[f"tasks/{k}/{name}"]=runtime.sha(p/name)
    for f in ("desk.py","lab.py","work.md","condition.md","protocol.md"):
        hashes[f]=runtime.sha(HERE/f)
    for f in ("develop-executable-skill/SKILL.md","develop-executable-skill/scripts/release.py",
              "learn-observable-task/scripts/run.py","learn-observable-task/scripts/worker.py"):
        hashes[str((SKILL/f).relative_to(HERE.parents[1]))]=runtime.sha(SKILL/f)
    persist(HERE/"inputs.json",hashes)
    out=HERE/"checks"
    out.mkdir()
    for k in "SM":
        rng=random.Random(460100+ord(k))
        cases=[]
        for i in range(64):
            p=[rng.randrange(10) for _ in range(10)]
            row=dict(params=p)
            for policy in ("baseline","reference"):
                row[policy]=play(k,p,policy)
            cases.append(row)
        persist(out/(k+".json"),cases)
        counts=Counter((v["baseline"]["row"]["status"],v["reference"]["row"]["status"]) for v in cases)
        print(k,counts)
        require(all(status in ("won","lost") for pair in counts for status in pair),"runtime")
        require(counts[("lost","won")] and counts[("won","won")],"differentiation")
        frozen[k]=dict(example=next(i for i,c in enumerate(cases) if
                      c["baseline"]["row"]["status"]==c["reference"]["row"]["status"]=="won"))
    persist(out/"index.json",frozen)


def packet(k,arm):
    dev=(HERE/"work.md").read_text()
    if arm=="C":
        dev+="\n"+(HERE/"condition.md").read_text()
    skill=(SKILL/"develop-executable-skill/SKILL.md").read_text().split("## 2")[1].split("## 3")[0]
    idx=read(HERE/"checks/index.json")[k]["example"]
    s=read(HERE/f"checks/{k}.json")[idx]
    return {"brief":dev,"method.md":"## 2"+skill,
            "rules.md":(task(k)/"rules.md").read_text(),
            "baseline.py":(task(k)/"baseline.py").read_text(),
            "example.json":encode(dict(p=s["params"],trace=s["baseline"]["tape"]))}


def shuffle():
    dest=HERE/"allocation.json"
    if dest.exists():
        raise FileExistsError(dest)
    mapping={}
    for k in "SM":
        bit=secrets.randbits(1)
        for j in range(2):
            mapping[k+str(j)]="BC"[j^bit]
    persist(dest,mapping)


if __name__=="__main__":
    if sys.argv[1]=="preflight":
        preflight()
    if sys.argv[1]=="shuffle":
        shuffle()
    if sys.argv[1]=="launch":
        for who in sys.argv[3:]:
            save(Path(sys.argv[2]),who,"dev",packet(who[0],read(HERE/"allocation.json")[who]))
