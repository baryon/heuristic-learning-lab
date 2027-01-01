"""T38 immutable archive, split registry, and frozen policy metadata."""
from pathlib import Path
import json
import random
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from submit import digest,hashes
REPO = ROOT.parents[1]
SKILLS = REPO/".agents/skills"
GEN = SKILLS/"build-adaptive-rgb"
CORE = SKILLS/"learn-observable-task"
sys.path[:0] = [str(GEN/"scripts"),str(CORE/"scripts")]
import bundle
import run as runner

IDS = tuple(t+n for t in "SIP" for n in "12")
ARMS = "ARC"
MODES = ("stress","standard")
COUNTS = {"train":(80,20),"valid":(80,20),"blind":(300,300),"offline":(10,10),
          **{"check"+str(i):(30,0) for i in (1,2,3)}}
BASE = "base"


def check(ok,why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(Path(path).read_text())


def keep(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists():
        tmp = path.with_suffix(path.suffix+".part")
        tmp.write_bytes(data)
        tmp.rename(path)
    check(path.read_bytes()==data,path)


def obj(path,item):
    keep(path,(json.dumps(item,ensure_ascii=False,separators=(",",":"))+"\n").encode())


def receipt(tag,paths=None):
    p = ROOT/"receipts"/(tag+".json")
    if paths is not None:
        items = {}
        for f in paths:
            for g in ([f] if f.is_file() else [f/k for k in hashes(f)]):
                items[str(g.relative_to(REPO))] = digest(g)
        check(items,tag)
        if not p.exists():
            obj(p,dict(time=time.time_ns(),files=items))
        check(items==load(p)["files"],tag)
    row = load(p)
    for name,h in row["files"].items():
        check(digest(REPO/name)==h,name)
    return row["time"]


def root(i):
    return ROOT/"runs38"/i


def taskdir(i):
    return ROOT/"tasks"/i[0]


def task(i):
    return runner.load_task(taskdir(i))


def folder(i,v):
    if v=="base":
        return taskdir(i)
    return root(i)/"source"/v[:2]


def src(i,v):
    return folder(i,v)/("baseline.py" if v==BASE else "ablate.py" if v.endswith("x") else "policy.py")


def meta(i,v):
    if v==BASE or v.endswith("x"):
        return dict(route="code",visits=0,sim_steps=0)
    return load(folder(i,v)/"meta.json")


def weights(i,v):
    kind = meta(i,v)["route"]
    return bundle.inspect_source(src(i,v).read_bytes(),kind,None if kind=="code" else "WEIGHTS")


def initial(a):
    return "C0" if a=="C" else "A0"


def pairs(i,g):
    return load(root(i)/"cases"/(g+".json"))["games"]


def check_splits(t):
    judge = task(t)
    used = set(range(200))
    seen = set()
    families = set()
    for seed in range(200):
        for v in MODES:
            b = judge.make(seed,v)
            seen.add(b.case_id)
            if t=="I":
                families.add(b.family)
    if t=="I":
        for scene in load(taskdir(t)/"demo.json"):
            families.add(scene["family"])
    for i in (t+"1",t+"2"):
        for path in sorted((root(i)/"cases").glob("*.json")):
            g = path.stem
            receipt(i+"-"+g+"-draw")
            records = pairs(i,g)
            check([v for v,s,c in records]==[v for v,k in zip(MODES,COUNTS[g]) for _ in range(k)],g)
            for v,s,c in records:
                b = judge.make(s,v)
                check(s not in used and c not in seen and c==b.case_id,(i,g,v,s))
                used.add(s)
                seen.add(c)
                if t=="I":
                    check(b.family not in families,b.family)
                    families.add(b.family)
    return used,seen,families


def draw(i,g):
    p = root(i)/"cases"/(g+".json")
    tag = i+"-"+g+"-draw"
    if p.exists():
        receipt(tag)
        return
    gate = dict(train="design",valid=i+"-short",blind="freeze",offline="freeze")
    receipt(gate.get(g,i+"-round"+g[-1]))
    used,seen,families = check_splits(i[0])
    judge = task(i)
    games = []
    for v,k in zip(MODES,COUNTS[g]):
        step = k if g=="offline" else 1
        for _ in range(k//step):
            for attempt in range(100000):
                start = secrets.randbelow(2**63-step-200)+200
                block = [(s,judge.make(s,v)) for s in range(start,start+step)]
                if len({b.case_id for s,b in block})<step:
                    continue
                if i[0]=="I" and len({b.family for s,b in block})<step:
                    continue
                if all(s not in used and b.case_id not in seen and getattr(b,"family",None) not in families
                       for s,b in block):
                    break
            else:
                raise ValueError("no compatible unique batch")
            for s,b in block:
                games.append([v,s,b.case_id])
                seen.add(b.case_id)
                used.add(s)
                if i[0]=="I":
                    families.add(b.family)
    obj(p,dict(time=time.time_ns(),games=games))
    receipt(tag,[p])


def assignment(seed):
    rng = random.Random(seed)
    d = {}
    for i in IDS:
        first = rng.sample(list("AC"),2)
        later = rng.sample(list(ARMS),3)
        d[i] = {a:i+"-"+str(j) for j,a in enumerate(first)}
        d[i].update({a+"+":i+"-"+str(j+2) for j,a in enumerate(later)})
    return d


def register():
    path = ROOT/"allocation.json"
    if not path.exists():
        seed = secrets.randbits(63)
        obj(path,dict(seed=seed,slots=assignment(seed)))
    check(load(path)["slots"]==assignment(load(path)["seed"]),"allocation")
    receipt("design",[ROOT/p for p in ("protocol.md","author.md","developer.md","allocation.json",
            "common.py","submit.py","host.py","develop.py","metrics.py","calibrate.py","tasks","calibration.json",
            "regression/check.sh")]+[GEN,CORE,REPO/"prompts/Codex_T38.md"])


def build(i,v,out):
    from argparse import Namespace
    import os
    kind = meta(i,v)["route"]
    here = Path.cwd()
    try:
        os.chdir(REPO)
        config = Namespace(task=taskdir(i).relative_to(REPO),policy=src(i,v),expected=digest(src(i,v)),
                           version=v,route=kind,weights=None if kind=="code" else "WEIGHTS",
                           out=out,max_parameters=8192,max_bytes=512*1024)
        return bundle.build(config)
    finally:
        os.chdir(here)


def package_size(i,v):
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        try:
            return build(i,v,Path(tmp)/("play-"+task(i).info["id"]))
        except ValueError:
            return 512*1024+1
