"""Host dispatch. A new context owns exactly one anonymous slot."""
import difflib
from pathlib import Path
import shutil
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import *


def slot(work,i,a):
    return work/load(ROOT/"allocation.json")["slots"][i][a]


def package(i,a,work,later):
    v = initial(a)
    d = slot(work,i,a+("+" if later else ""))
    d.mkdir(parents=True,exist_ok=True)
    for f in [ROOT/"submit.py",ROOT/"developer.md",taskdir(i)/"task.json",src(i,BASE)]:
        keep(d/f.name,f.read_bytes())
    if i[0]=="I":
        keep(d/"demo.json",(taskdir(i)/"demo.json").read_bytes())
    if a!="C":
        keep(d/"SKILL.md",(GEN/"SKILL.md").read_bytes())
    obj(d/"role.json",dict(stage="revision" if later else "first",route="code" if a=="C" else "adaptive"))
    obj(d/"base.json",feedback(i,BASE,not later))
    if later:
        for k in hashes(folder(i,v)):
            keep(d/"0"/k,(folder(i,v)/k).read_bytes())
        check(hashes(d/"0")==hashes(folder(i,v)),v)
    return hashes(d)


def begin(work):
    register()
    for i in IDS:
        evaluate(i,"train",[BASE])
        snapshots = {a:package(i,a,work,False) for a in "AC"}
        obj(root(i)/"first.json",snapshots)
        receipt(i+"-first",[root(i)/"first.json"])


def handin(i,v):
    return root(i)/"journal"/(v+".json")


def file_for(i,a,n):
    return root(i)/"decisions"/(a+str(n)+".json")


def past(i,a,n):
    return load(file_for(i,a,n))


def parent_at(i,a,n):
    k = past(i,a,n)["parent"]
    return a+str(k) if k else initial(a)


def feedback_at(i,a,n):
    v = initial(a) if n==0 else a+str(n)
    return dict(**feedback(i,v,a!="R"),**past(i,a,n))


def ingest(work,i,a,n):
    d = slot(work,i,a+("+" if n else ""))
    v = a+str(n)
    target = folder(i,v)
    plan = load(d/f"plan{n}.json")
    finish = load(d/f"done{n}.json")
    source = d/str(n)
    check(hashes(source)==finish["hashes"] and digest(source/"plan.md")==plan["plan"],v)
    start = load(d/"start.json")["time"]
    if n>1:
        start = max(start,load(root(i)/f"return{n-1}.json")[a]["time"])
    check(start<=plan["time"]<=finish["time"],"time")
    for k in finish["hashes"]:
        keep(target/k,(source/k).read_bytes())
    m = meta(i,v)
    previous = past(i,a,n-1)["parent"] if n else None
    check(m["parent"]==previous==plan["parent"],(v,"parent"))
    check(m["route"]=="code" or (a!="C" and m["route"] in ("hybrid","model")),"route")
    delta = difflib.unified_diff(src(i,parent_at(i,a,n-1) if n else BASE).read_text().splitlines(True),
                                 src(i,v).read_text().splitlines(True),fromfile="parent",tofile=v,n=0)
    patch = root(i)/"patches"/(v+".patch")
    # Mark files without a trailing newline in the same way as diff.
    keep(patch,"".join(line if line.endswith("\n") else line+"\n\\ No newline at end of file\n"
                       for line in delta).encode())
    prior = load(handin(i,a+str(n-1))) if n>1 else {}
    wall = (finish["time"]-start)/1e9+prior.get("stage_s",0)
    common = load(handin(i,initial(a))) if n else {}
    steps = m["sim_steps"]+prior.get("steps",common.get("steps",0))
    w = weights(i,v)
    obj(handin(i,v),dict(slot=d.name,plan=plan,submission=finish,start=start,stage_s=wall,steps=steps,
        compliant=(steps<=3000000 and wall<=(1500 if n else 1200) and w["parameters"]<=8192
                   and package_size(i,v)<=512*1024),weights=w,
        digest=digest(src(i,v))))
    receipt(i+"-"+v,[target,handin(i,v),patch])


def decision(i,a,n):
    v = a+str(n) if n else initial(a)
    cost = load(handin(i,v))
    s = stats(i,"train",v)
    promoted = False
    parent = misses = 0
    if n:
        prev = past(i,a,n-1)
        old = parent_at(i,a,n-1)
        p = stats(i,"train",old)["by"]
        g = "check"+str(n)
        c = stats(i,g,v)
        promoted = (cost["compliant"] and qualifies(s) and qualifies(c)
                    and s["by"]["stress"]>p["stress"]
                    and s["by"]["standard"][0]>=p["standard"][0]-1
                    and c["by"]["stress"]>stats(i,g,old)["by"]["stress"])
        parent = n if promoted else prev["parent"]
        misses = 0 if promoted else prev["misses"]+1
    stop = (misses>=2 or n==3 or cost["steps"]>=3000000 or
            (n>0 and cost["stage_s"]>=1500) or
            (sum(val[0] for val in s["by"].values())==100 and not s["errors"]))
    return dict(parent=parent,promoted=promoted,misses=misses,stop=stop)


def active(i,n):
    if not n:
        return list("AC")
    return [a for a in ARMS if file_for(i,a,n-1).exists() and not past(i,a,n-1)["stop"]]


def collect(work,i,n):
    arms = active(i,n)
    check(arms,"nothing to submit")
    flag = root(i)/f"return{n}.json"
    if flag.exists():
        return
    for a in arms:
        d = slot(work,i,a+("+" if n else ""))
        while not (d/f"done{n}.json").exists():
            time.sleep(1)
        ingest(work,i,a,n)
    versions = [a+str(n) for a in arms]
    if n==0:
        copies = {a:package(i,a,work,True) for a in ARMS}
        check(copies["A"]==copies["R"],"different inputs")
        obj(root(i)/"copies.json",copies)
        receipt(i+"-copies",[root(i)/"copies.json"])
    receipt(i+"-round"+str(n),[handin(i,v) for v in versions])
    evaluate(i,"train",versions)
    if n:
        evaluate(i,"check"+str(n),versions+[parent_at(i,a,n-1) for a in arms])
    returns = {}
    for a in (arms if n else ARMS):
        obj(file_for(i,a,n),decision(i,a,n))
        d = slot(work,i,a+"+")
        body = feedback_at(i,a,n)
        output = d/f"feedback{n}.json"
        obj(output,body)
        returns[a] = dict(digest=digest(output),time=output.stat().st_mtime_ns)
        print(i,n,a,past(i,a,n),flush=True)
    obj(flag,returns)
    receipt(i+"-return"+str(n),[flag]+[file_for(i,a,n) for a in returns])


def last(i,a):
    n = max(n for n in range(4) if file_for(i,a,n).exists())
    check(past(i,a,n)["stop"],"unfinished path")
    return n


def shortlist(i):
    return {a:list(dict.fromkeys([BASE,initial(a),parent_at(i,a,last(i,a))])) for a in ARMS}


def combine(d):
    return list(dict.fromkeys(v for group in d.values() for v in group))


def choose(i,a):
    candidates = shortlist(i)[a]
    b = stats(i,"valid",BASE)["by"]
    eligible = []
    for v in candidates[1:]:
        s = stats(i,"valid",v)["by"]
        if (load(handin(i,v))["compliant"] and s["stress"][0]>=b["stress"][0]+2 and all(
            qualifies(stats(i,g,v)) and stats(i,g,v)["by"]["standard"][0]>=stats(i,g,BASE)["by"]["standard"][0]-1
            for g in ("train","valid"))):
            eligible.append(v)
    def key(v):
        s = stats(i,"valid",v)["by"]
        return s["stress"]+s["standard"]
    return max(eligible,key=key,default=BASE)


def selection(i):
    best = {a:choose(i,a) for a in ARMS}
    names = list(dict.fromkeys([BASE,"A0","C0"]+list(best.values())))
    tests = {v:v+"x" for v in names if meta(i,v)["route"]!="code"}
    names.extend(tests.values())
    return dict(best=best,ablations=tests,blind={v:digest(src(i,v)) for v in names})


def validate(i):
    d = shortlist(i)
    obj(root(i)/"shortlist.json",d)
    receipt(i+"-short",[root(i)/"shortlist.json"])
    evaluate(i,"valid",combine(d))
    obj(root(i)/"selection.json",selection(i))
    receipt(i+"-selection",[root(i)/"selection.json"])


def freeze():
    obj(ROOT/"freeze.json",{i:selection(i) for i in IDS})
    receipt("freeze",[ROOT/"freeze.json",ROOT/"classification.md"]+
            [root(i)/"selection.json" for i in IDS])


def blind(i):
    frozen = load(ROOT/"freeze.json")[i]
    check(frozen==selection(i),"selection changed")
    evaluate(i,"blind",frozen["blind"])
    draw(i,"offline")


if __name__=="__main__":
    cmd,*args = sys.argv[1:]
    if cmd=="begin":
        begin(Path(args[0]))
    elif cmd=="round":
        collect(Path(args[0]),args[1],int(args[2]))
    elif cmd=="validate":
        for i in args:
            validate(i)
    elif cmd=="freeze":
        freeze()
    elif cmd=="blind":
        for i in (args or IDS):
            blind(i)
