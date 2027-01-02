"""Freeze the T42 references and one extra probe. Draw only after sealing."""
from pathlib import Path
import sys
import json
import time
HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"adoption"
sys.path.insert(0,str(OLD))
import scoring as t42
from design import (REPO,prior,runner,keep,obj,sha,load,require,encode,pool,random,
                    secrets,math,hashlib,itertools,shutil,tempfile,lru_cache,N,LIMIT)
sys.path.insert(0,str(HERE))
ARMS = "IVTR"
MODES = t42.PHASES["new"]
TASK = HERE/"task"
NAME = "play-paper-probe"
DEPLOY = REPO/".agents/skills"/NAME
CHUNK = 25


def source(a):
    return HERE/"T.py" if a=="T" else t42.source("I" if a=="I" else "V")


def assemble(write=False):
    for item in (HERE/"baseline.sha256").read_text().splitlines():
        h,p = item.split()
        require(sha(HERE/p)==h,p)
    info = load(OLD/"task/task.json")
    info.update(id="paper-probe",title="纸镇夜灯定向验证")
    files = {source("T"):source("V").read_bytes()+b"\n"+(HERE/"redirect.py").read_bytes(),
             TASK/"judge.py":(OLD/"task/judge.py").read_bytes(),
             TASK/"task.json":(json.dumps(info,ensure_ascii=False,indent=2)+"\n").encode()}
    for p,body in files.items():
        if write:
            keep(p,body)
        require(p.read_bytes()==body,p)


def seal(tag,paths=None):
    f = HERE/"seals"/(tag+".json")
    if paths is not None:
        files = {str(p.relative_to(REPO)):sha(p) for p in paths}
        if not f.exists():
            obj(f,dict(time=time.time_ns(),files=files))
        require(files==load(f)["files"],tag)
    data = load(f)
    for p,h in data["files"].items():
        require(sha(REPO/p)==h,p)
    return data["time"]


def freeze():
    t42.freeze()
    t42.seal("scored")
    assemble()
    files = [HERE/k for k in ("protocol.md","decision.md","baseline.sha256","plan43.py","T.py",
             "redirect.py","task/judge.py","task/task.json","trials43.py","score43.py","test43.py")]
    files += [OLD/k for k in ("scoring.py","design.py","trial.py","seals/design.json","seals/draw.json")]
    seal("design",files)


def devices():
    return load(HERE/"devices.json")


@lru_cache(None)
def known():
    t42.seal("draw")
    used = set()
    for directory in (OLD,t42.OLD):
        used.update(tuple(d["old"]) for d in load(directory/"devices.json"))
        judge = runner.load_task(directory/"task")
        for m,seed in load(directory/"offline-cases.json").items():
            used.update(tuple(judge.make(int(seed)+i,m).spec["old"]) for i in range(10))
    return used


def draw(check=False):
    seal("design")
    p,q = HERE/"devices.json",HERE/"offline-cases.json"
    population = [t for t in t42.eligible() if t not in known()]
    if not check and not p.exists():
        rng = secrets.SystemRandom()
        kinds = ["echo","notch"]*(N//2)
        rng.shuffle(kinds)
        obj(p,[W.instance(t,s,k) for t,s,k in zip(rng.sample(population,N),
               rng.sample(range(100,2**62),N),kinds)])
    rows = devices()
    keys = {tuple(d["old"]) for d in rows}
    require(len(keys)==len(rows)==len({d["seed"] for d in rows})==N and keys<=set(population),"sample")
    for kind in ("echo","notch"):
        require(sum(d["kind"]==kind for d in rows)==N//2,"balanced")
    for d in rows:
        require(d==W.instance(tuple(d["old"]),int(d["seed"]),d["kind"]) and
                sorted(d["order"])==list(range(49)),"device")
    used = keys|known()
    if not check and not q.exists():
        seeds = {}
        for m in ("standard","stress"):
            while True:
                start = secrets.randbelow(2**62)
                ids = {tuple(W.make(start+i,m).spec["old"]) for i in range(10)}
                if len(ids)==10 and not ids&used:
                    break
            used.update(ids)
            seeds[m] = str(start)
        obj(q,seeds)
    extra = {tuple(W.make(int(s)+n,m).spec["old"]) for m,s in load(q).items() for n in range(10)}
    require(len(extra)==20 and not extra&(keys|known()),"offline")
    seal("draw",[p,q])
    print(len(population),"eligible",len(rows),"new",len(extra),"acceptance",flush=True)


if __name__=="__main__" and sys.argv[1]=="assemble":
    assemble(True)
else:
    W = runner.load_task(TASK)
    if __name__=="__main__":
        if sys.argv[1]=="freeze":
            freeze()
        elif sys.argv[1]=="draw":
            draw()
