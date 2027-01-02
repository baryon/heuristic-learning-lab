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

N=20
MAX_ID=20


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


import gzip
import operator
from desk import DIRECTION, archive

KEYS="AKL"
OPS=dict(eq=operator.eq,ne=operator.ne,le=operator.le,ge=operator.ge)


def accounts():
    return read(HERE/"allocation.json")


def actions(row):
    return [a for _,a,_ in row["tape"]]


def test_guard(guard, rgb):
    require(type(guard) is list and 1<=len(guard)<=4, "guard")
    checks=[]
    for term in guard:
        require(type(term) is list and len(term)==3, "term")
        i,op,value=term
        require(type(i) is type(value) is int and 0<=i<len(rgb) and 0<=value<256
                and type(op) is str and op in OPS, "term")
        checks.append(OPS[op](rgb[i],value))
    return all(checks)


def worker_run(k,p,stop=None,override=None,expected=None):
    """Stop before deciding, or override once. Keep advice separate from execution."""
    module=runtime.load_task(task(k))
    game=module.Game(p.copy())
    start=time.perf_counter_ns()
    tape,actual,us=[],[],[]
    w=runtime.Worker(task(k)/"baseline.py",len(game.image()))
    try:
        mode=w.receive().decode()
        require(mode=="seccomp","isolation")
        for t in range(module.info["limit"]):
            rgb=game.image()
            if stop==t:
                return dict(prefix=actual,image=base64.b64encode(rgb).decode())
            mark=time.perf_counter_ns()
            a,why=w.decide(rgb)
            us.append((time.perf_counter_ns()-mark)//1000)
            tape.append([base64.b64encode(rgb).decode(),a,why])
            if override and t<=override[0]:
                require(tape[-1]==expected["tape"][t],"prefix")
                if t==override[0]:
                    a=override[1]
            actual.append(a)
            game.step(a)
            if game.status!="playing":
                break
        if stop is not None:
            return dict(prefix=actual,image=None)
        require(game.status in ("won","lost"),"status")
        require(override is None or len(tape)>override[0],"early")
        return dict(tape=tape,actual=actual,step_us=us,wall_us=(time.perf_counter_ns()-start)//1000,
                    row=dict(status=game.status,steps=len(tape),score=game.score,mode=mode))
    finally:
        w.close()


def trigger(row):
    return (row and row["state"]=="done" and row["charge"]==2 and
            row["a"]["row"]["status"]=="won" and row["b"]["row"]["status"]=="lost")


def validate(k,m,book):
    for field in ("prediction","refute"):
        require(type(m.get(field)) is str and 0<len(m[field].strip())<=600,field)
    args=set(m)-{"id","prediction","refute"}
    if args=={"a","b"}:
        require(valid_scene(m["a"]) and valid_scene(m["b"]),"digits")
        require(sum(i!=j for i,j in zip(m["a"],m["b"]))==1,"one field")
        return
    require(args=={"source","t","u"},"keys")
    require(all(type(m[x]) is int for x in args),"integers")
    orig=book.get(str(m["source"]))
    require(orig and orig["state"]=="done" and orig["charge"]==2 and
            orig["b"]["row"]["status"]=="lost","source")
    t,u=m["t"],m["u"]
    require(0<=t<len(orig["b"]["tape"]),"step")
    require(u in range(runtime.load_task(task(k)).ACTIONS) and
            u!=actions(orig["b"])[t],"different legal action")
    return orig


def result(row):
    answer=dict(id=row["body"]["id"],state=row["state"],charge=row["charge"])
    for q in "ab":
        if q in row:
            entry=row[q]
            answer[q]=dict(outcome=entry["row"]["status"],trace=entry["tape"])
            if "actual" in entry:
                answer[q]["actual"]=entry["actual"]
    if row.get("reason"):
        answer["reason"]=row["reason"]
    return answer


def ledger(base):
    return read(base/"ledger.json") if (base/"ledger.json").exists() else {}


def history(base):
    return encode(sorted([result(v) for v in ledger(base).values()],key=lambda x:x["id"]))


def cost(m):
    return 1 if "source" in m and not set(m)&{"a","b"} else 2


def offer(base,k,m,runner=play):
    if type(m) is not dict or type(m.get("id")) is not int or not 1<=m["id"]<=MAX_ID:
        return {"error":"id"}
    key=str(m["id"])
    data=ledger(base)
    if key in data:
        return result(data[key]) if data[key]["sha"]==digest(m) else {"error":"conflict"}
    if (base/"receipt.json").exists():
        return {"error":"closed"}
    if sum(x["charge"] for x in data.values())+cost(m)>N:
        return {"error":"budget"}
    item=data[key]=dict(body=m,sha=digest(m),time=time.time(),charge=cost(m),sequence=len(data)+1,state="charged")
    dest=base/"ledger.json"
    persist(dest,data)
    try:
        original=validate(k,m,data)
    except ValueError as exc:
        item.update(state="invalid",reason=str(exc))
    else:
        for side in ("b" if original else "ab"):
            item["state"]="started-"+side
            persist(dest,data)
            try:
                if original:
                    item[side]=worker_run(k,original["body"]["b"],override=(m["t"],m["u"]),expected=original["b"])
                else:
                    item[side]=runner(k,m[side])
                require(item[side]["row"]["status"] in ("won","lost"),"runtime")
            except Exception as exc:
                item.update(state="interrupted",error=repr(exc))
                break
            persist(dest,data)
        else:
            item["state"]="done"
    persist(dest,dict(data,**{key:dict(item,end=time.time())}))
    return result(item)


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
    for k in KEYS:
        p=task(k)
        for name in ("judge.py","task.json","baseline.py","reference.py","rules.md"):
            hashes[f"tasks/{k}/{name}"]=runtime.sha(p/name)
    for f in ("desk.py","lab.py","work.md","condition.md","protocol.md","freeze.md","author.md"):
        hashes[f]=runtime.sha(HERE/f)
    for f in ("develop-executable-skill/SKILL.md","develop-executable-skill/scripts/release.py",
              "learn-observable-task/scripts/run.py","learn-observable-task/scripts/worker.py"):
        hashes[str((SKILL/f).relative_to(HERE.parents[1]))]=runtime.sha(SKILL/f)
    persist(HERE/"inputs.json",hashes)
    out=HERE/"checks"
    out.mkdir()
    for k in KEYS:
        rng=random.Random(470100+ord(k))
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
            "example.json":encode(dict(ACTIONS=runtime.load_task(task(k)).ACTIONS,p=s["params"],trace=s["baseline"]["tape"]))}


def shuffle():
    dest=HERE/"allocation.json"
    assert not dest.exists()
    mapping={}
    for k in KEYS:
        for offset in (0,2):
            bit=secrets.randbits(1)
            for j in range(2):
                mapping[k+str(j+offset)]="BC"[j^bit]
    persist(dest,mapping)


def dossier(name,sub="developers"):
    data=json.loads(gzip.decompress((HERE/sub/(name+".json.gz")).read_bytes()))
    return {key:json.loads(body) if key.endswith(".json") else body for key,body in data.items()}


def collect(pool):
    for name in accounts():
        archive(pool,name,HERE/"developers")
        d=dossier(name)
        receipt=d["receipt.json"]
        require(digest(receipt["body"])==receipt["sha"]==d["closed"],"seal")
        persist(HERE/"developers"/(name+".json"),receipt["body"])


if __name__=="__main__":
    op=sys.argv[1]
    if op=="shuffle":
        shuffle()
    if op=="preflight":
        assert not (HERE/"inputs.json").exists()
        preflight()
    if op=="launch":
        for name in accounts():
            save(Path(sys.argv[2]),name,"dev",packet(name[0],accounts()[name]))
    if op=="collect":
        collect(Path(sys.argv[2]))
