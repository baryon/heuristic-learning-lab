"""Coordinate independent developers and paired forward predictions on fixed T31 tasks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import difflib
import json
from pathlib import Path
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/"method"
sys.path.insert(0,str(OLD))
from run_study import keep, obj, load, lab, sha, policy, load_task, TASKS, episode, require, ranking, paired, evidence

LOCK = load(ROOT/"lock.json")
IDS = LOCK["tasks"]
AUTHORS = LOCK["authors"]
CODES = [i+a for i in IDS for a in AUTHORS]
SPLITS = list(LOCK["sizes"])
FINAL = SPLITS[3:]
ARCH = ROOT/"records"
CASES = ROOT/"cases"
RECEIPTS = ROOT/"receipts"
FIELDS = ("status","score","steps","trace","mode")


def locked():
    for name,h in LOCK["files"].items():
        require(sha(ROOT/name)==h,name)
    require(lab.core_hashes()==load(OLD.parent/"blind/generator-lock.json")["core"],"G0")


def seal(key,paths):
    file = RECEIPTS/(key+".json")
    if not file.exists():
        obj(file,dict(time=time.time_ns(),files={str(p.relative_to(ROOT)):sha(p) for p in paths}))
    for name,h in load(file)["files"].items():
        require(sha(ROOT/name)==h,key)


def sealed(key):
    path = RECEIPTS/(key+".json")
    require(path.is_file(),"incomplete stage "+key)
    seal(key,[])
    return load(path)["time"]


def casefile(i,k):
    return CASES/i/(k+".json")


def old_cases(i,task):
    seeds = {0,*range(31500,31510)}
    seen = {task.make(0,"standard").case_id}
    for seed in range(31500,31510):
        for mode in ("standard","stress"):
            seen.add(task.make(seed,mode).case_id)
    files = list((OLD/"studies"/(i+"G0")/"cases").glob("*.json"))
    if i=="2":
        files.append(OLD/"incident/unused-confirm-1.json")
    for path in files:
        for seed,case in load(path)["pairs"]:
            seeds.add(seed)
            seen.add(case)
    for mode in ("standard","stress"):
        for r in load(OLD/"offline"/(i+"G0")/mode/"episodes.json")["results"]:
            seeds.add(r["seed"])
            seen.add(r["case"])
    return seeds,seen


def draw(i,keys,verify=False):
    task = load_task(TASKS/i)
    seeds,seen = old_cases(i,task)
    for k in SPLITS:
        file = casefile(i,k)
        variant = "stress" if k=="stress" else "standard"
        if not file.exists() and k not in keys:
            continue
        size = LOCK["sizes"][k]
        if not file.exists():
            require(not verify,"missing cases")
            chosen = []
            batch_seeds,batch_ids = set(),set()
            for _ in range(size*100):
                seed = secrets.randbits(63)
                if seed in seeds or seed in batch_seeds:
                    continue
                case = task.make(seed,variant).case_id
                if case in seen or case in batch_ids:
                    continue
                chosen.append([seed,case])
                batch_seeds.add(seed)
                batch_ids.add(case)
                if len(chosen)==size:
                    break
            require(len(chosen)==size,"insufficient distinct cases")
            obj(file,dict(time=time.time_ns(),pairs=chosen))
        pairs = load(file)["pairs"]
        require(len(pairs)==size,"budget")
        for seed,case in pairs:
            require(seed not in seeds and case not in seen,"overlap")
            require(task.make(seed,variant).case_id==case,"case reconstruction")
            seeds.add(seed)
            seen.add(case)


def source(g):
    return OLD/"records"/g[0]/"v0.py" if g[1]=="A" else ARCH/g/"candidate.py"


def result(g,k):
    return ROOT/"results"/g/(k+".json")


def rows(g,k):
    batch = load(result(g,k))
    require(batch["source"]==sha(source(g)) and batch["cases"]==sha(casefile(g[0],k)),"provenance")
    require(batch["fields"]==list(FIELDS),"result fields")
    return [dict(seed=seed,case=sid,**dict(zip(FIELDS,r,strict=True)))
            for (seed,sid),r in zip(load(casefile(g[0],k))["pairs"],batch["rows"],strict=True)]


def evaluate(job):
    g,k,rerun = job
    dest = result(g,k)
    if dest.exists() and not rerun:
        return ranking(rows(g,k))
    task = load_task(TASKS/g[0])
    variant = "stress" if k=="stress" else "standard"
    values,actions = [],[]
    t = time.monotonic()
    for seed,ident in load(casefile(g[0],k))["pairs"]:
        steps = [] if k in FINAL else None
        r,_ = episode(task,source(g),seed,variant,trace=steps)
        if steps is not None:
            actions.append([step[1] for step in steps])
        require(r["case"]==ident,"wrong case")
        values.append(r)
    elapsed = time.monotonic()-t
    if rerun:
        if k in FINAL:
            require(load(dest)["actions"]==actions,"actions changed")
        for actual,saved in zip(values,rows(g,k),strict=True):
            actual["mode"] = saved["mode"]
            require(actual==saved,f"trajectory mismatch {g} {k}")
    else:
        data = dict(source=sha(source(g)),cases=sha(casefile(g[0],k)),seconds=elapsed,
                    fields=FIELDS,rows=[[r[f] for f in FIELDS] for r in values])
        if k in FINAL:
            data["actions"] = actions
        keep(dest,(json.dumps(data,separators=(",",":"))+"\n").encode())
    return ranking(values)


def run(groups,keys,rerun=False):
    jobs = [(g,k,rerun) for k in keys for g in groups]
    with ProcessPoolExecutor(max_workers=min(16,len(jobs))) as pool:
        results = list(pool.map(evaluate,jobs))
    print("checked" if rerun else "evaluated",len(jobs),"batches",flush=True)
    if not rerun and len(jobs)<=12:
        print(dict(zip((g+"."+k for g,k,_ in jobs),results)),flush=True)


def packet(i,verify=False):
    g = i+"A"
    src = source(g)
    task = load_task(TASKS/i)
    saved = rows(g,"train")
    indices = evidence.examples(saved)
    sample = []
    for ix in indices:
        steps = []
        actual,_ = episode(task,src,saved[ix]["seed"],trace=steps)
        actual["mode"] = saved[ix]["mode"]
        require(actual==saved[ix],"example")
        sample.append(dict(index=ix,frames=steps))
    brief = dict(rows=[evidence.visible(r) for r in saved],examples=indices,parent=sha(src))
    for name,data in (("brief.json",brief),("frames.json",sample)):
        dest = ARCH/g/name
        if not verify:
            obj(dest,data)
        require(load(dest)==data,"training packet")


def prepare(work):
    for i in IDS:
        draw(i,["train"])
    run([i+"A" for i in IDS],["train"])
    for i in IDS:
        packet(i)
        home = ARCH/(i+"A")
        files = [home/"brief.json",home/"frames.json"]
        seal("packet-"+i,[*files,casefile(i,"train"),result(i+"A","train")])
        for a in AUTHORS:
            dest = work/(i+a)
            for p in (*files,ROOT/"interface.md",ROOT/"assignment.md",TASKS/i/"task.json"):
                keep(dest/p.name,p.read_bytes())
            keep(dest/"parent.py",source(i+"A").read_bytes())

def proposed(work,g):
    sealed("packet-"+g[0])
    require(not (work/g/"candidate.py").exists(),"proposal must come first")
    path = ARCH/g/"proposal.md"
    keep(path,(work/g/path.name).read_bytes())
    require(path.read_text().strip(),"empty proposal")
    seal("proposal-"+g,[path])


def feedback(g,keys):
    data = {}
    for k in keys:
        a,b = rows(g[0]+"A",k),rows(g,k)
        data[k] = dict(parent=ranking(a),candidate=ranking(b),paired=paired(a,b),
                       rows=[dict(parent=evidence.visible(x),candidate=evidence.visible(y))
                             for x,y in zip(a,b,strict=True)])
    return data


def send(work,g,name,keys):
    path = ARCH/g/(name+".json")
    obj(path,feedback(g,keys))
    seal(name+"-"+g,[path,*(result(h,k) for k in keys for h in (g[0]+"A",g))])
    keep(work/g/path.name,path.read_bytes())


def candidates(work,groups):
    for g in groups:
        sealed("proposal-"+g)
        dest = ARCH/g
        keep(source(g),policy(work/g/"candidate.py"))
        keep(dest/"change.md",(work/g/"change.md").read_bytes())
        before = source(g[0]+"A").read_text().splitlines(True)
        after = source(g).read_text().splitlines(True)
        diff = difflib.unified_diff(before,after,"parent.py","candidate.py")
        keep(dest/"changes.patch","".join(diff).encode())
        seal("source-"+g,[source(g),dest/"changes.patch",dest/"change.md"])
    run(groups,["train"])
    for g in groups:
        send(work,g,"train",["train"])


def prediction(data):
    require(set(data)=={"p","reason","risk"},"forecast fields")
    require(type(data["p"]) in (float,int) and 0<=data["p"]<=1,"probability")
    require(all(isinstance(data[k],str) and data[k].strip() for k in ("reason","risk")),"explanation")
    return data["p"]


def register(work,g,name):
    sealed(("train-" if name=="first" else "extra-")+g)
    src = work/g/(name+".json")
    require(sha(work/g/"candidate.py")==sha(source(g)),"changed source")
    require(sha(work/g/"proposal.md")==sha(ARCH/g/"proposal.md"),"changed proposal")
    if name=="last":
        require(sha(work/g/"first.json")==sha(ARCH/g/"first.json"),"first prediction changed")
    p = prediction(load(src))
    dest = ARCH/g/src.name
    keep(dest,src.read_bytes())
    seal(name+"-"+g,[dest])
    print(g,name,p)


def extra(work,i):
    groups = [i+a for a in AUTHORS]
    for g in groups:
        sealed("first-"+g)
    keys = ["confirm","validation"]
    draw(i,keys)
    seal("draw-"+i,[casefile(i,k) for k in keys])
    run([i+"A",*groups],keys)
    for g in groups:
        send(work,g,"extra",keys)


def final():
    for g in CODES:
        sealed("last-"+g)
        sealed("source-"+g)
    for i in IDS:
        draw(i,FINAL)
    seal("draw-final",[casefile(i,k) for i in IDS for k in FINAL])
    groups = [i+a for i in IDS for a in ["A",*AUTHORS]]
    run(groups,FINAL)
    seal("finished",[result(g,k) for g in groups for k in FINAL])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("action",choices=("prepare","proposed","candidates","first","extra","last","final"))
    cli.add_argument("groups",nargs="*")
    args = cli.parse_args()
    locked()
    work,action,groups = args.work,args.action,args.groups
    require(all(g in (IDS if action=="extra" else CODES) for g in groups),"unknown group")
    if action=="prepare":
        prepare(work)
    elif action=="final":
        final()
    elif action=="candidates":
        candidates(work,groups)
    else:
        for g in groups:
            if action in ("first","last"):
                register(work,g,action)
            elif action=="extra":
                extra(work,g)
            else:
                proposed(work,g)


if __name__=="__main__":
    main()
