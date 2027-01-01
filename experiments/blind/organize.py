"""Coordinate independent authors around the unchanged, single-study G0 API."""
import argparse
import ast
import base64
import difflib
import json
import os
import platform
import random
import secrets
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SKILLS = REPO/".agents"/"skills"
G0 = SKILLS/"learn-observable-task"
sys.path.insert(0,str(G0/"scripts"))
import lab
from run import sha,load,load_task,task_files,episode,check_package
from lab import Study,read_rows,require,ranking,paired,describe

TASK = ROOT/"task"
STUDIES = ROOT/"studies"
ARCH = ROOT/"record"
GROUPS = [str(i)+arm for i in range(1,4) for arm in "BCD"]
INITIAL = ["1","2","3"]
LOCK = load(ROOT/"generator-lock.json")


def verify_g0():
    require(lab.core_hashes()==LOCK["core"]==load(REPO/"experiments/transfer/generator-lock.json")["core"],"G0")
    for name,h in LOCK["files"].items():
        require(sha(ROOT/name)==h,"protocol")


def keep(p,b):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.exists():
        require(p.read_bytes()==b,f"refusing change {p}")
    else:
        with p.open("xb") as out:
            out.write(b)


def obj(p,data):
    keep(p,(json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())


def receipt(stage,paths,**fields):
    dest = ARCH/(stage+".json")
    if not dest.exists():
        obj(dest,dict(time=time.time_ns(),files={str(p.relative_to(ROOT)):sha(p) for p in paths},**fields))
    for n,h in load(dest)["files"].items():
        require(sha(ROOT/n)==h,stage)


def package_name():
    return "play-"+load(TASK/"task.json")["id"]


def code(p):
    b = p.read_bytes()
    require(len(b)<=12000,"source budget")
    tree = ast.parse(b)
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            names = [n.name for n in node.names] if isinstance(node,ast.Import) else [node.module]
            require(all(n in ("collections","functools","itertools","math","json") for n in names),"imports")
    return b


def common(home,form):
    home.mkdir(exist_ok=True)
    for p in (TASK/"task.json",ARCH/"initial.rgb",ROOT/"forms"/"interface.md",ROOT/"forms"/form):
        keep(home/("assignment.md" if p.name==form else p.name),p.read_bytes())


def task(work):
    verify_g0()
    for n in ("task.json","judge.py","design.md"):
        keep(TASK/n,(work/"author"/n).read_bytes())
    require(not (SKILLS/package_name()).exists(),"name collision")
    judge = load_task(TASK)
    info = judge.info
    for k in ("title","width","height","limit","legend","rules"):
        require(info[k],k)
    example = judge.make(0,"standard")
    frame = example.image()
    require(isinstance(frame,bytes) and len(frame)==3*info["width"]*info["height"],"public frame")
    keep(ARCH/"initial.rgb",frame)
    receipt("task-lock",[*TASK.iterdir(),*(ROOT/"forms").iterdir(),ARCH/"initial.rgb"],
            example=example.case_id,seed=0)
    for team in INITIAL:
        common(work/team,"initial.md")


def prep(work):
    verify_g0()
    for team in INITIAL:
        home = work/team
        p = ARCH/team/"initial.md"
        keep(p,(home/"initial.md").read_bytes())
        for n in ("base.py","v0.py"):
            keep(ARCH/team/n,code(home/n))
        for g in GROUPS:
            if g[0]!=team or (STUDIES/g/"plan.json").exists():
                continue
            lab.prepare(SimpleNamespace(task=TASK,study=STUDIES/g,base=ARCH/team/"base.py",
                v0=ARCH/team/"v0.py",rounds=LOCK["rounds"],**LOCK["sizes"]))
    receipt("initial-lock",[p for t in INITIAL for p in (ARCH/t).glob("*.*")]+
            [STUDIES/g/"plan.json" for g in GROUPS])
    share("train")
    parallel(train)


def share(split):
    # All studies use exactly one unmodified G0 draw, including confirmation.
    lead = Study(STUDIES/GROUPS[0])
    pairs = lead.cases_for(split)
    example = load(ARCH/"task-lock.json")
    require(all(i!=example["example"] and s!=example["seed"] for s,i in pairs),"example overlap")
    name = "cases/"+split+".json"
    for g in GROUPS[1:]:
        keep(STUDIES/g/name,(lead.root/name).read_bytes())
        require(Study(STUDIES/g).cases[split]==pairs,"pairing")


def parallel(fn,groups=GROUPS):
    with ProcessPoolExecutor(max_workers=len(groups)) as pool:
        return list(pool.map(fn,groups))


def train(g):
    Study(STUDIES/g).train()


def capture(study,index,version="v0"):
    saved = read_rows(study.root/"results"/("train."+version+".csv"))[index]
    frames = []
    row,_ = episode(study.judge(),study.policy(version),saved["seed"],trace=frames)
    require(row==saved,"feedback mismatch")
    return dict(status=row["status"],score=row["score"],frames=[f for f in frames if f[0] is not None])


def feedback(work,team):
    home = ARCH/team
    study = Study(STUDIES/(team+"C"))
    rows = read_rows(study.root/"results/train.v0.csv")
    for k in "BD":
        require(rows==read_rows(STUDIES/(team+k)/"results/train.v0.csv"),"same parent")
    path = home/"sample.json"
    if not path.exists():
        obj(path,dict(time=time.time_ns(),C=secrets.randbits(63),D=secrets.randbits(63)))
    sample = load(path)
    pools = {"C":[i for i,v in enumerate(rows) if v["status"]!="won"],"D":list(range(len(rows)))}
    size = min(8,len(pools["C"]))
    chosen = {k:random.Random(sample[k]).sample(v,size) for k,v in pools.items()}
    raw = {k:[capture(study,i) for i in v] for k,v in chosen.items()}
    length = min(sum(len(d["frames"]) for d in v) for v in raw.values())
    out = {}
    for k,items in raw.items():
        remaining = length
        out[k] = []
        for i,d in enumerate(items):
            # Allocate the common transition budget in draw order, retain terminal suffixes.
            n = min(len(d["frames"]),remaining)
            if n:
                out[k].append(dict(**{u:d[u] for u in ("status","score")},frames=d["frames"][-n:],
                                   omitted=len(d["frames"])-n))
                remaining -= n
        require(not remaining,"matched")
        obj(home/k/"feedback.json",out[k])
    obj(home/"draw.json",dict(indices=chosen,budget=length,failures=len(pools["C"])))
    for k in "BCD":
        dst = work/(team+k)
        common(dst,"rewrite.md")
        keep(dst/"v0.py",(home/"v0.py").read_bytes())
        if k!="B":
            keep(dst/"feedback.json",(home/k/"feedback.json").read_bytes())
    receipt("feedback-"+team,[path,home/"draw.json",home/"C/feedback.json",home/"D/feedback.json"])



def deliver(g):
    return ARCH/g[0]/g[1]


def proposed(work,groups):
    for g in groups:
        p = deliver(g)/"proposal.md"
        keep(p,(work/g/p.name).read_bytes())
        s = Study(STUDIES/g)
        if not s.proposal(1).exists():
            s.propose(p.read_text())
        require(load(s.proposal(1))["hypothesis"]==p.read_text(),"proposal")
        receipt("proposal-"+g,[p,s.proposal(1)])


def revisions(work,groups):
    for g in groups:
        proposed(work,[g])
        dst = deliver(g)
        for n in ("change.md","candidate.py"):
            src = work/g/n
            keep(dst/n,code(src) if n.endswith(".py") else src.read_bytes())
        before = (ARCH/g[0]/"v0.py").read_text().splitlines(True)
        after = (dst/"candidate.py").read_text().splitlines(True)
        diff = difflib.unified_diff(before,after,"v0.py","candidate.py")
        keep(dst/"changes.patch","".join(diff).encode())
        receipt("submission-"+g,[dst/n for n in ("candidate.py","change.md","changes.patch")])


def compare(g):
    s = Study(STUDIES/g)
    if not s.decision(1).exists():
        s.compare(*s.progress(),deliver(g)/"candidate.py")
    decision = load(s.decision(1))
    reports = []
    for v in ("v0","v1"):
        rows = read_rows(s.root/"results"/("train."+v+".csv"))
        reports.append(describe(rows))
    return dict(comparison=decision["comparison"]["train"],v0=reports[0],v1=reports[1])


def checks(work):
    revisions(work,GROUPS)
    share("confirm-1")
    results = parallel(compare)
    for g,res in zip(GROUPS,results,strict=True):
        obj(deliver(g)/"training.json",res)
        obj(work/g/"training.json",res)
    receipt("comparisons",[STUDIES/g/"decision-1.json" for g in GROUPS])


def freeze(g):
    s = Study(STUDIES/g)
    best = s.freeze()
    package = ROOT/"exports"/g/package_name()
    s.package(package,best)
    return ranking(read_rows(s.root/"results"/("validation."+best+".csv")))


def select(work):
    for g in GROUPS:
        p = deliver(g)/"review.md"
        keep(p,(work/g/p.name).read_bytes())
    receipt("reviews",[deliver(g)/"review.md" for g in GROUPS])
    share("validation")
    ranks = dict(zip(GROUPS,parallel(freeze),strict=True))
    selected = max(GROUPS,key=ranks.get)
    src = ROOT/"exports"/selected/package_name()
    dst = SKILLS/package_name()
    if not dst.exists():
        shutil.copytree(src,dst)
    require(check_package(dst)==check_package(src),"formal export")
    receipt("selection",[STUDIES/g/"freeze.json" for g in GROUPS]+
            [ROOT/"exports"/g/package_name()/"manifest.json" for g in GROUPS],
            ranks=ranks,selected=selected,manifest=sha(dst/"manifest.json"))
    print("validation only",ranks,selected,flush=True)


def finish(g):
    s = Study(STUDIES/g)
    s.finish(ROOT/"exports"/g/package_name())
    # G0 deliberately tests only the chosen version. Audit discarded attempts separately.
    if load(s.root/"freeze.json")["selected"]!="v1":
        for split in ("test","stress"):
            out = deliver(g)/(split+".discarded.json")
            if not out.exists():
                t = time.monotonic()
                data = []
                variant = "stress" if split=="stress" else "standard"
                for seed,ident in s.cases[split]:
                    row,_ = episode(s.judge(),s.policy("v1"),seed,variant)
                    require(row["case"]==ident,"holdout")
                    data.append(row)
                obj(out,dict(seconds=time.monotonic()-t,rows=data,policy=sha(s.policy("v1"))))


def holdout():
    require((ARCH/"selection.json").is_file(),"no winner yet")
    for k in ("test","stress"):
        share(k)
    parallel(finish)
    receipt("finished",[STUDIES/g/"archive.json" for g in GROUPS])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("task","prep","feedback","proposed","revisions","checks","select","holdout"))
    cli.add_argument("work",type=Path)
    cli.add_argument("groups",nargs="*")
    args = cli.parse_args()
    verify_g0()
    if args.action in ("proposed","revisions"):
        globals()[args.action](args.work,args.groups)
    elif args.action=="feedback":
        for team in INITIAL:
            feedback(args.work,team)
    elif args.action=="holdout":
        holdout()
    else:
        globals()[args.action](args.work)


if __name__=="__main__":
    main()
