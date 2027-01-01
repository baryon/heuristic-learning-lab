"""Seal the design, historical inputs, plans, and the single blind decision per candidate."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
T34 = ROOT.parent/"challenge"
sys.path.insert(0,str(T34))
from trial import (REC as PREV_REC,MAP,IDS,source,load,sha,require,keep,obj,ranks,packet,
                   groups,train_files,lock as previous_lock,seal as previous_seal)

LOCK = ROOT/"lock.json"
RECORD = ROOT/"records"
GROUPS = load(MAP)
CODES = sorted(sum(GROUPS.values(),[]))
PARENTS = [i+"A" for i in IDS]
POOLS = ["pool"+str(i) for i in range(5)]
KEYS = POOLS+["stress"]


def digest(paths):
    return {os.path.relpath(p,ROOT):sha(p) for p in paths}


def seal(name,files,check=False):
    f = ROOT/"receipts"/(name+".json")
    hashes = digest(files)
    if not check and not f.exists():
        obj(f,dict(time=time.time_ns(),files=hashes))
    record = load(f)
    require(record["files"]==hashes,"receipt "+name)
    return record["time"]


def locked(create=False):
    previous_lock()
    previous_seal("train",train_files(),True)
    require(groups()==GROUPS,"old admission")
    files = [ROOT/k for k in ["protocol.md","assignment.md","design.py"]]
    files += [T34/k for k in ["lock.json","trial.py","variants.py","receipts/train.json"]]
    files += sorted((T34/"cases").glob("*/*.json"))
    h = digest(files)
    if create and not LOCK.exists():
        obj(LOCK,dict(commit="ca83c01b0d9e01deaf136efd90700d11b7b4e544",time=time.time_ns(),files=h))
    require(load(LOCK)["files"]==h,"protocol")


def mapping(j):
    return {str(n+1):g for n,g in enumerate(GROUPS[j])}


def identity(g):
    j = next(j for j,items in GROUPS.items() if g in items)
    return j,str(GROUPS[j].index(g)+1)


def material(j):
    return {**packet(j),"assignment.md":(ROOT/"assignment.md").read_bytes()}


def rate(n,signed=False):
    return type(n) in (int,float) and math.isfinite(n) and (-1 if signed else 0)<=n<=1


def validate(plan):
    require(set(plan)=={"reason","allocation","strata"},"plan fields")
    for k in ("reason","allocation"):
        require(type(plan[k])==str and plan[k].strip(),k)
    cells = plan["strata"]
    require(isinstance(cells,list) and 2<=len(cells)<=4,"strata")
    for c in cells:
        require(set(c)=={"size","take","gain","loss"},"cell fields")
        n,t = c["size"],c["take"]
        require(type(n)==type(t)==int and n%50==0 and 5<=t<=n,"cell size")
        require(rate(c["gain"]) and rate(c["loss"]) and c["gain"]+c["loss"]<=1,"probability")
    require(sum(c["size"] for c in cells)==650 and sum(c["take"] for c in cells)==130,"budget")


def verdict(v):
    require(set(v)=={"weighted","estimate","adopt","reason"},"verdict fields")
    require(rate(v["weighted"],True) and rate(v["estimate"],True),"signed estimate")
    require(type(v["adopt"])==bool and type(v["reason"])==str and v["reason"].strip(),"decision")


def plans(j):
    return [RECORD/j/name for name in ("rank.py","plan.json")]


def register(work,j,first):
    directory = work/j
    data = material(j)
    dest = RECORD/j
    if first:
        files = plans(j)
    else:
        seal("plan"+j,plans(j),True)
        seal("sample"+j,[dest/"sample.json"],True)
        for f in plans(j)+[dest/"sample.json"]:
            data[f.name] = f.read_bytes()
        files = [dest/"verdict.json"]
    for f in files:
        data[f.name] = (directory/f.name).read_bytes()
    require({str(p.relative_to(directory)):p.read_bytes() for p in directory.rglob("*") if p.is_file()}==data,
            "changed files "+j)
    doc = json.loads(data[files[-1].name])
    require(set(doc)==set(mapping(j)),"candidate keys")
    for key,v in doc.items():
        if first:
            validate(v)
            ranks(directory/"rank.py",key,json.loads(data["train.json"])["scenes"])
        else:
            verdict(v)
    for f in files:
        keep(f,data[f.name])
    seal(("plan" if first else "decision")+j,files)
    print(j,[([c["take"] for c in v["strata"]] if first else v["adopt"]) for v in doc.values()])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("action",choices=["prepare","plan","decision"])
    cli.add_argument("panels",nargs="*")
    args = cli.parse_args()
    locked(args.action=="prepare")
    if args.action=="prepare":
        for j in GROUPS:
            for name,content in material(j).items():
                keep(args.work/j/name,content)
        print(GROUPS)
    else:
        for j in args.panels:
            require(j in GROUPS,"group")
            register(args.work,j,args.action=="plan")
