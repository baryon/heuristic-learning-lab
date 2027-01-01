"""T34 host. The pool supplies visible features only, before any paired labels are requested."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants import ROOT,IDS,CODES,PARENTS,PREV,OLD,source,render
REVIEW = ROOT.parent/"review"
sys.path.insert(0,str(REVIEW))
from coordinate import (obj,keep,load,sha,require,policy,previous_lock,load_task,TASKS,episode,
                        old_cases,stats,paired_rows,brier,prediction,FIELDS)

WORKER = ROOT.parents[1]/".agents/skills/learn-observable-task/scripts/worker.py"
LOCK = ROOT/"lock.json"
REC = ROOT/"records"
MAP = ROOT/"groups.json"
ARM = ("active","random","think")
TEST = ["test"+str(i) for i in range(10)]
FINAL = TEST+["stress"]
KEYS = ["train","pool1","pool2","pool3"]+FINAL
SIZE = {"train":100,**{k:650 if k.startswith("pool") else 300 for k in KEYS[1:]}}


def digest(files):
    return {os.path.relpath(p,ROOT):sha(p) for p in files}


def seal(name,files,verify=False):
    dest = ROOT/"receipts"/(name+".json")
    sig = digest(files)
    if not verify and not dest.exists():
        obj(dest,dict(time=time.time_ns(),files=sig))
    saved = load(dest)
    require(saved["files"]==sig,"altered "+name)
    return saved["time"]


def lock(start=False):
    previous_lock()
    files = [ROOT/k for k in ("protocol.md","assignment.md","trial.py","variants.py")]
    files += [REVIEW/"coordinate.py",PREV/"host.py",PREV/"analyze.py",PREV/"lock.json",WORKER]
    for d in (PREV,REVIEW):
        files.extend(sorted((d/"cases").glob("*/*.json")))
    for g in PARENTS+CODES:
        if len(g)==3 and int(g[1:])>5:
            if start:
                keep(source(g),render(g))
            require(render(g)==source(g).read_bytes(),"variant")
        policy(source(g))
        files.append(source(g))
    if start and not LOCK.exists():
        obj(LOCK,dict(commit="8a9703d60dfcaa1f4b0065c052e9169bb17c048f",time=time.time_ns(),
                      sizes=SIZE,files=digest(files)))
    saved = load(LOCK)
    require(saved["sizes"]==SIZE and saved["files"]==digest(files),"lock")


def casefile(i,k):
    return ROOT/"cases"/i/(k+".json")


def draw(keys,verify=False):
    for i in IDS:
        task = load_task(TASKS/i)
        seeds,seen = old_cases(i,task)
        for d in (PREV,REVIEW):
            for f in (d/"cases"/i).glob("*.json"):
                for seed,sid in load(f)["pairs"]:
                    seeds.add(seed)
                    seen.add(sid)
        for k in KEYS:
            f,n = casefile(i,k),SIZE[k]
            if not f.exists() and i+k not in keys:
                continue
            mode = "stress" if k=="stress" else "standard"
            if not f.exists():
                require(not verify,"missing "+i+k)
                picks,local,layouts = [],set(),set()
                for _ in range(n*100):
                    seed = secrets.randbits(63)
                    if seed in seeds or seed in local:
                        continue
                    sid = task.make(seed,mode).case_id
                    if sid in seen or sid in layouts:
                        continue
                    local.add(seed)
                    layouts.add(sid)
                    picks.append([seed,sid])
                    if len(picks)==n:
                        break
                require(len(picks)==n,"draw")
                obj(f,dict(time=time.time_ns(),pairs=picks))
            pairs = load(f)["pairs"]
            require(len(pairs)==n,"size")
            for seed,sid in pairs:
                require(seed not in seeds and sid not in seen,"overlap")
                require(task.make(seed,mode).case_id==sid,"rebuild")
                seeds.add(seed)
                seen.add(sid)


def scene(i,rgb):
    if i=="1":
        def pixel(y,x):
            return rgb[69*y+3*x:69*y+3*x+3]
        def bar(y,x,n):
            return n-rgb[69*y+3*x:69*y+3*(x+n):3].count(53)
        src = {pixel(y,0):j for j,y in enumerate((3,5,7,9))}
        vil = {pixel(y,12):j for j,y in enumerate((3,5,7,9,11))}
        return dict(stock=[bar(y,3,7) for y in (3,5,7,9)],
                    routes=[[src[pixel(y,x)] for x in (15,18)] for y in (3,5,7,9,11)],
                    peaks=[vil[pixel(0,x)] for x in (0,4,8)],
                    orders=[[vil[pixel(y,3)],bar(y,6,3),bar(y,10,7)] for y in (13,15,18,20)])
    green = rgb[1::3]
    heads = [150+150*r for r in range(4)]+[5+5*c for c in range(5)]
    table = {63:5,85:7,110:9,165:10,216:11}
    return dict(values=[[table[green[r+c]] for c in heads[4:]] for r in heads[:4]],
                k=[green[h+60:h+64].count(255) for h in heads],
                pred=[{235:0,64:1,227:2}[green[h]] for h in heads],
                hot=next(r for r,h in enumerate(heads[:4]) if green[h+90]==118))


@lru_cache(None)
def scenes(i,k):
    task = load_task(TASKS/i)
    return [scene(i,task.make(s,"standard").image()) for s,_ in load(casefile(i,k))["pairs"]]


def ranks(path,key,features):
    policy(path)
    frames = [json.dumps([key,x]).encode().ljust(1024) for x in features]
    require(all(len(f)==1024 for f in frames),"frame size")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d)/"screen.py"
        f.write_bytes(path.read_bytes()+b'\nimport json\ndef decide(frame):\n    return priority(*json.loads(frame)), "rank"\n')
        task = subprocess.run([sys.executable,"-ISB",str(WORKER),str(f),"1024"],
                              cwd=d,env={},input=b"".join(frames),capture_output=True,timeout=15)
    lines = task.stdout.splitlines()
    require(task.returncode==0 and len(lines)==1+len(frames),"rank "+str(lines[-1:]))
    values = [json.loads(x)[0] for x in lines[1:]]
    require(all(type(v) in (int,float) and math.isfinite(v) for v in values),"non-numeric rank")
    return values


def pick(scores,n):
    return sorted(sorted(range(len(scores)),key=scores.__getitem__,reverse=True)[:n])


def result(g,k,ref=False):
    return ROOT/"results"/g/(k+("-A" if ref else "")+".json")


def openings(g,k):
    if k not in ARM[:2]:
        return casefile(g[0],k),None
    j = next(j for j,v in load(MAP).items() if g in v)
    return casefile(g[0],"pool"+j[1]),load(REC/j/"selection.json")[g][k]


def rows(g,k,ref=False):
    f,index = openings(g,k)
    pairs = load(f)["pairs"]
    if index is not None:
        pairs = [pairs[j] for j in index]
    b = load(result(g,k,ref))
    require(b["cases"]==sha(f) and b["index"]==index and b["fields"]==list(FIELDS),"cases")
    require(b["source"]==sha(source(g[0]+"A" if ref else g)),"source")
    return [dict(seed=s,case=c,**dict(zip(FIELDS,r,strict=True)))
            for (s,c),r in zip(pairs,b["rows"],strict=True)]


def evaluate(job):
    g,k,ref,verify = job
    path = result(g,k,ref)
    if not verify and path.exists():
        rows(g,k,ref)
        return
    src = source(g[0]+"A" if ref else g)
    f,index = openings(g,k)
    cases = load(f)["pairs"]
    task = load_task(TASKS/g[0])
    data = []
    start = time.monotonic()
    for j in (range(len(cases)) if index is None else index):
        seed,sid = cases[j]
        r,_ = episode(task,src,seed,"stress" if k=="stress" else "standard")
        require(r["case"]==sid,"episode")
        data.append(r)
    if verify:
        for x,y in zip(data,rows(g,k,ref),strict=True):
            x["mode"] = y["mode"]
            require(x==y,"trajectory "+g+k)
    else:
        b = dict(source=sha(src),cases=sha(f),index=index,fields=FIELDS,seconds=time.monotonic()-start,
                 rows=[[r[key] for key in FIELDS] for r in data])
        keep(path,(json.dumps(b,separators=(",",":"))+"\n").encode())


def run(jobs,verify=False):
    with ProcessPoolExecutor(max_workers=min(len(jobs),16)) as pool:
        list(pool.map(evaluate,[(*job,verify) for job in jobs]))
    print("checked" if verify else "evaluated",len(jobs),"batches",flush=True)


def both(g,k):
    a = rows(g,k,True) if k in ARM[:2] else rows(g[0]+"A",k)
    return a,rows(g,k)


def outcomes(g,k):
    a,b = both(g,k)
    paired_rows(a,b)
    return [[int(x["status"]=="won"),x["score"],int(y["status"]=="won"),y["score"]]
            for x,y in zip(a,b,strict=True)]


def groups():
    groups = {}
    for i in IDS:
        passed = [g for g in CODES if g[0]==i and stats(paired_rows(*both(g,"train")))["better"]]
        for j in range(min(len(passed),3)):
            groups[i+str(j+1)] = passed[j::3]
    return groups


def local(j):
    return {str(k+1):g for k,g in enumerate(load(MAP)[j])}


def train_files():
    return [MAP]+[casefile(i,"train") for i in IDS]+[result(g,"train") for g in PARENTS+CODES]


def packet(j):
    table = local(j)
    data = dict(scenes=scenes(j[0],"train"),outcomes={k:outcomes(g,"train") for k,g in table.items()})
    doc = {"train.json":json.dumps(data).encode(),"assignment.md":(ROOT/"assignment.md").read_bytes(),
           "task.json":(TASKS/j[0]/"task.json").read_bytes(),"parent.py":source(j[0]+"A").read_bytes()}
    doc.update({"versions/"+k+".py":source(g).read_bytes() for k,g in table.items()})
    return doc


def prepare(work):
    draw([i+"train" for i in IDS])
    run([(g,"train",False) for g in PARENTS+CODES])
    obj(MAP,groups())
    seal("train",train_files())
    for j in load(MAP):
        doc = packet(j)
        for a in "BCD":
            for name,data in doc.items():
                keep(work/(j+a)/name,data)
    print(load(MAP))


def validate(j,doc,first):
    require(set(doc)==set(local(j)),"keys")
    for info in doc.values():
        base = {key:info[key] for key in ("p","reason","risk")}
        prediction(base)
        if first:
            require(type(info["limit"])==int and 1<=info["limit"]<=130,"limit")
            require(type(info["test"])==str and info["test"].strip(),"test")
        require(set(info)==(set(base)|{"test","limit"} if first else set(base)),"schema")


def first_files(p):
    return [REC/p/k for k in ("first.json","rank.py")]


def register(work,p,first):
    j = p[:2]
    data = packet(j)
    if not first:
        for f in first_files(p):
            data[f.name] = f.read_bytes()
        arm = load(REC/j/"arms.json")[p]
        if arm!="think":
            data["extra.json"] = extra(j,arm)
    files = first_files(p) if first else [REC/p/"last.json"]
    for f in files:
        data[f.name] = (work/p/f.name).read_bytes()
    require(data=={str(f.relative_to(work/p)):f.read_bytes() for f in (work/p).rglob("*") if f.is_file()},
            "workspace changed "+p)
    doc = json.loads(data[files[0].name])
    validate(j,doc,first)
    if first:
        for key in doc:
            ranks(work/p/"rank.py",key,scenes(j[0],"train"))
    for f in files:
        keep(f,data[f.name])
    seal(("first" if first else "last")+p,files)
    print(p,[v["p"] for v in doc.values()],flush=True)


def selection(j):
    arms = load(REC/j/"arms.json")
    p = next(p for p in arms if arms[p]=="active")
    uniform = load(REC/j/"uniform.json")
    require(len(uniform)==130 and uniform==sorted(set(uniform)) and 0<=min(uniform)<=max(uniform)<650,"uniform")
    pool = scenes(j[0],"pool"+j[1])
    return {g:dict(active=pick(ranks(REC/p/"rank.py",key,pool),130),random=uniform)
            for key,g in local(j).items()}


def extra(j,arm):
    pool = scenes(j[0],"pool"+j[1])
    idx = load(REC/j/"selection.json")
    return json.dumps({k:dict(scenes=[pool[t] for t in idx[g][arm]],outcomes=outcomes(g,arm))
                       for k,g in local(j).items()}).encode()


def jobs_for(j):
    return [(g,k,ref) for k in ARM[:2] for g in local(j).values() for ref in (True,False)]


def assign(work,j):
    for a in "BCD":
        register(work,j+a,True)
    d = REC/j
    if not (d/"arms.json").exists():
        obj(d/"arms.json",dict(zip([j+a for a in "BCD"],secrets.SystemRandom().sample(ARM,3))))
    arms = load(d/"arms.json")
    seal("arms"+j,[d/"arms.json"])
    k = "pool"+j[1]
    draw([j[0]+k])
    if not (d/"uniform.json").exists():
        obj(d/"uniform.json",sorted(secrets.SystemRandom().sample(range(650),130)))
    obj(d/"selection.json",selection(j))
    seal("draw"+j,[casefile(j[0],k),d/"selection.json",d/"uniform.json"])
    jobs = jobs_for(j)
    run(jobs)
    for p,arm in arms.items():
        if arm!="think":
            keep(work/p/"extra.json",extra(j,arm))
    seal("send"+j,[result(*job) for job in jobs])
    print(arms,flush=True)


def final_jobs():
    return [(g,k,False) for k in FINAL for g in PARENTS+sum(load(MAP).values(),[])]


def final():
    for j in load(MAP):
        for a in "BCD":
            seal("last"+j+a,[REC/(j+a)/"last.json"],True)
    seal("analysis",[ROOT/"score.py"])
    draw([i+k for i in IDS for k in FINAL])
    seal("final",[casefile(i,k) for i in IDS for k in FINAL])
    jobs = final_jobs()
    run(jobs)
    seal("finished",[result(*job) for job in jobs])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("action",choices=["start","assign","last","final"])
    cli.add_argument("panel",nargs="?")
    args = cli.parse_args()
    lock(args.action=="start")
    if args.action=="start":
        prepare(args.work)
    elif args.action=="assign":
        assign(args.work,args.panel)
    elif args.action=="last":
        for a in "BCD":
            register(args.work,args.panel+a,False)
    else:
        final()
