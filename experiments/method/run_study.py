"""Host-only coordination for T31. G0 owns random draws, comparisons and exports."""
import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
import difflib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT.parents[1]/".agents"/"skills"
sys.path.insert(0,str(SKILLS/"test-rgb-hypotheses"/"scripts"))
import evidence
import lab
from lab import Study,read_rows,require,ranking,paired,describe
from run import load,load_task,sha,episode,check_package,task_files

LOCK = load(ROOT/"lock.json")
IDS = list(LOCK["tasks"])
ARMS = [i+g for i in IDS for g in ("G0","G1")]
ARCH = ROOT/"records"
STUDIES = ROOT/"studies"
TASKS = ROOT/"tasks"


def locked():
    for name,h in LOCK["files"].items():
        require(sha(ROOT/name)==h,name)
    require(lab.core_hashes()==load(ROOT.parent/"blind/generator-lock.json")["core"],"G0 changed")


def keep(p,b):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.exists():
        require(p.read_bytes()==b,"changed "+str(p))
    else:
        with p.open("xb") as f:
            f.write(b)


def obj(p,data):
    keep(p,(json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())


def stamp(key,paths,**info):
    dest = ROOT/"receipts"/(key+".json")
    if not dest.exists():
        obj(dest,dict(time=time.time_ns(),files={str(p.relative_to(ROOT)):sha(p) for p in paths},**info))
    record = load(dest)
    for name,digest in record["files"].items():
        require(sha(ROOT/name)==digest,key)


def policy(path):
    b = path.read_bytes()
    require(len(b)<=12000,"source budget")
    for node in ast.walk(ast.parse(b)):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            names = [n.name for n in node.names] if isinstance(node,ast.Import) else [node.module]
            require(all(n in ("json","functools","math","itertools","collections") for n in names),"import")
    compile(b,"<policy>","exec")
    return b


def package(g):
    return ROOT/"exports"/g/("play-"+load(TASKS/g[0]/"task.json")["id"])


def files(home,i,forms):
    for p in [TASKS/i/"task.json",ARCH/i/"initial.rgb",*(ROOT/"forms"/(f+".md") for f in forms)]:
        keep(home/p.name,p.read_bytes())


def task(work,i):
    dest = TASKS/i
    for f in ("judge.py","task.json","design.md"):
        keep(dest/f,(work/("setter"+i)/f).read_bytes())
    game = load_task(dest)
    info = game.info
    for k in ("id","title","limit","legend","rules","width","height"):
        require(info[k],"public interface")
    require(not (SKILLS/("play-"+info["id"])).exists(),"id collision")
    sample = game.make(0,"standard")
    b = sample.image()
    require(len(b)==info["width"]*info["height"]*3 and sample.status=="playing","public frame")
    pic = ARCH/i/"initial.rgb"
    keep(pic,b)
    stamp("task-"+i,[dest/f for f in ("task.json","judge.py","design.md")]+[pic],example=sample.case_id)
    files(work/("A"+i),i,["initial","interface"])
    print(i,info["title"],info["width"],info["height"],info["limit"])


def share(i,split):
    ref = Study(STUDIES/(i+"G0"))
    pairs = ref.cases_for(split)
    example = load(ROOT/"receipts"/("task-"+i+".json"))["example"]
    require(all(c!=example and seed!=0 for seed,c in pairs),"public example")
    name = "cases/"+split+".json"
    keep(STUDIES/(i+"G1")/name,(ref.root/name).read_bytes())
    require(Study(STUDIES/(i+"G1")).cases[split]==pairs,"mismatched draw")


def deliver(work,g,n):
    folder = ARCH/g/str(n)
    s = Study(STUDIES/g)
    doc = evidence.brief(s,folder,n)
    dest = work/g
    if n==1:
        forms = ["interface","generator","rewrite",g[1:]]
        if g.endswith("1"):
            forms.extend(["method","forecast"])
        files(dest,g[0],forms)
    keep(dest/str(n)/"parent.py",s.policy(doc["parent"]).read_bytes())
    for f in ("brief.json","frames.json"):
        keep(dest/str(n)/f,(folder/f).read_bytes())
    stamp(f"packet-{g}-{n}",[folder/"brief.json",folder/"frames.json"])
    print(g,n,doc["parent"],ranking(doc["rows"]),doc["examples"],flush=True)


def initial(work,i):
    home = work/("A"+i)
    dest = ARCH/i
    for f in ("base.py","v0.py","initial.md"):
        keep(dest/f,policy(home/f) if f.endswith(".py") else (home/f).read_bytes())
    stamp("initial-"+i,[dest/n for n in ("base.py","v0.py","initial.md")])
    groups = [i+"G0",i+"G1"]
    for g in groups:
        if not (STUDIES/g/"plan.json").exists():
            lab.prepare(SimpleNamespace(study=STUDIES/g,task=TASKS/i,base=dest/"base.py",
                        v0=dest/"v0.py",rounds=LOCK["rounds"],**LOCK["sizes"]))
    share(i,"train")
    for g in groups:
        Study(STUDIES/g).train()
        deliver(work,g,1)


def proposal(work,g,n):
    source = work/g/str(n)
    folder = ARCH/g/str(n)
    s = Study(STUDIES/g)
    if g.endswith("1"):
        name = "forecast.json"
        evidence.predict(s,folder,n,load(source/name))
    else:
        name = "proposal.md"
        content = (source/name).read_text()
        if not s.proposal(n).exists():
            s.propose(content)
        require(load(s.proposal(n))["hypothesis"]==content,"proposal")
        keep(folder/name,(source/name).read_bytes())
    require(not (source/"candidate.py").exists() or (ROOT/"receipts"/f"proposal-{g}-{n}.json").exists(),
            "candidate before registration")
    stamp(f"proposal-{g}-{n}",[s.proposal(n),folder/name])

def candidate(work,g,n):
    dest = ARCH/g/str(n)
    source = work/g/str(n)
    s = Study(STUDIES/g)
    require((ROOT/"receipts"/f"proposal-{g}-{n}.json").exists(),"unregistered proposal")
    for name in ("candidate.py","change.md"):
        keep(dest/name,policy(source/name) if name.endswith(".py") else (source/name).read_bytes())
    old = s.policy(load(s.proposal(n))["parent"]).read_text()
    new = (dest/"candidate.py").read_text()
    diff = difflib.unified_diff(old.splitlines(True),new.splitlines(True),"parent.py","candidate.py")
    keep(dest/"changes.patch","".join(diff).encode())
    stamp(f"candidate-{g}-{n}",[dest/k for k in ("candidate.py","change.md","changes.patch")])
    share(g[0],f"confirm-{n}")
    # The old instance does not know about the just-shared draw.
    s = Study(STUDIES/g)
    if not s.decision(n).exists():
        s.compare(*s.progress(),dest/"candidate.py")
    feedback = evidence.review(s,dest,n,forecast=g.endswith("1"))
    obj(dest/"review.json",feedback)
    keep(source/"review.json",(dest/"review.json").read_bytes())
    stamp(f"compare-{g}-{n}",[s.decision(n),dest/"review.json"])
    print(g,n,feedback["rank"],feedback["observed"],feedback.get("cases"))
    if n<LOCK["rounds"]:
        deliver(work,g,n+1)


def reflect(work,g,n):
    p = ARCH/g/str(n)/"reflection.md"
    keep(p,(work/g/str(n)/p.name).read_bytes())
    stamp(f"reflection-{g}-{n}",[p])


def choose(g):
    s = Study(STUDIES/g)
    picked = s.freeze()
    s.package(package(g),picked)
    check_package(package(g))
    return picked


def finish(g):
    s = Study(STUDIES/g)
    s.finish(package(g))
    winner = load(s.root/"freeze.json")["selected"]
    for version in ("v1","v2"):
        if winner==version:
            continue
        for split in ("test","stress"):
            out = ARCH/g/version/(split+".json")
            if not out.exists():
                variant = "stress" if split=="stress" else "standard"
                t = time.monotonic()
                rows = []
                for seed,ident in s.cases[split]:
                    row,_ = episode(s.judge(),s.policy(version),seed,variant)
                    require(row["case"]==ident,"wrong case")
                    rows.append(row)
                obj(out,dict(seconds=time.monotonic()-t,policy=sha(s.policy(version)),rows=rows))


def batch(action):
    if action=="select":
        for g in ARMS:
            for n in (1,2):
                require((ARCH/g/str(n)/"reflection.md").exists(),"missing review")
        for i in IDS:
            share(i,"validation")
        with ProcessPoolExecutor(max_workers=6) as pool:
            choices = dict(zip(ARMS,pool.map(choose,ARMS),strict=True))
        stamp("selection",[p for g in ARMS for p in (STUDIES/g/"freeze.json",package(g)/"manifest.json")],
              choices=choices)
        print(choices)
    else:
        require((ROOT/"receipts/selection.json").exists(),"no selection")
        for i in IDS:
            for k in ("test","stress"):
                share(i,k)
        with ProcessPoolExecutor(max_workers=6) as pool:
            list(pool.map(finish,ARMS))
        stamp("finished",[STUDIES/g/"archive.json" for g in ARMS])


def main():
    locked()
    cli = argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("stage",choices=("task","initial","proposal","candidate","reflect","select","holdout"))
    cli.add_argument("groups",nargs="*")
    args = cli.parse_args()
    if args.stage in ("select","holdout"):
        batch(args.stage)
    elif args.stage in ("task","initial"):
        for i in args.groups:
            require(i in IDS,"unknown task")
            globals()[args.stage](args.work,i)
    else:
        for tag in args.groups:
            g,n = tag.split(".")
            require(g in ARMS and int(n) in (1,2),"unknown round")
            globals()[args.stage](args.work,g,int(n))


if __name__=="__main__":
    main()
