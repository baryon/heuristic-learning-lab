"""Build the observers from frozen T41 bytes and draw the T42 paired blocks."""
from pathlib import Path
import sys
import time
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"invalidation"))
import contract as previous
from contract import (REPO,prior,runner,keep,obj,sha,load,require,encode,pool,random,
                      secrets,math,hashlib,itertools,shutil,tempfile)
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
OLD = previous.HERE
TASK = HERE/"task"
NAME = "play-paper-adoption"
DEPLOY = REPO/".agents/skills"/NAME
ARMS = "IVLD"
N = 400
PHASES = {"history":("N","E1","E2","K","X"),"new":("N","E1","E2","B","K","X")}
LIMIT = 28


def source(arm):
    return HERE/"versions"/(arm+".py")


def assemble(write=False):
    previous.seal("program")
    previous.seal("design")
    bodies = {TASK/"judge.py":(OLD/"task/judge.py").read_bytes()+b"\n"+(HERE/"extension.py").read_bytes()}
    for a in ARMS:
        ext = (HERE/"adopt.py").read_text().replace('RULE = "V"',f'RULE = "{a}"')
        bodies[source(a)] = (OLD/"policy.py").read_bytes()+b"\n"+ext.encode()
    for p,body in bodies.items():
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
    assemble()
    previous.freeze()
    files = [HERE/k for k in ("protocol.md","design.py","adopt.py","extension.py","task/judge.py",
             "task/task.json","trial.py","scoring.py","test_adoption.py")]+[source(a) for a in ARMS]
    files.extend([OLD/f for f in ("contract.py","policy.py","task/judge.py","devices.json",
                                   "offline-cases.json","scores.json")])
    files.extend(OLD/"results/A"/(m+".json") for m in PHASES["history"])
    seal("design",files)


@lru_cache(None)
def eligible():
    previous.seal("draw")
    previous.seal("offline-draw")
    old = runner.load_task(OLD/"task")
    used = {tuple(t["old"]) for t in cases("history")}
    for m,start in load(OLD/"offline-cases.json").items():
        used.update(tuple(old.make(int(start)+n,m).spec["old"]) for n in range(10))
    return [t for t in previous.available() if t not in used]


def cases(phase):
    return load((OLD if phase=="history" else HERE)/"devices.json")


def draw(check=False):
    seal("design")
    p,q = HERE/"devices.json",HERE/"offline-cases.json"
    possible = eligible()
    if not check and not p.exists():
        rng = secrets.SystemRandom()
        initial = rng.sample(possible,N)
        seeds = rng.sample(range(100,2**62),N)
        kinds = ["echo","notch"]*(N//2)
        rng.shuffle(kinds)
        obj(p,[W.instance(t,s,k) for t,s,k in zip(initial,seeds,kinds)])
    data = cases("new")
    keys = {tuple(d["old"]) for d in data}
    require(len(data)==len(keys)==len({d["seed"] for d in data})==N,"count")
    require(sum(d["kind"]=="notch" for d in data)==N//2 and keys<=set(possible),"sample")
    for d in data:
        require(d==W.instance(tuple(d["old"]),int(d["seed"]),d["kind"]),"draw")
    if not check and not q.exists():
        seeds = {}
        used = keys|{tuple(t["old"]) for t in cases("history")}
        for m in ("standard","stress"):
            while True:
                start = secrets.randbelow(2**62)
                trial = {tuple(W.make(start+n,m).spec["old"]) for n in range(10)}
                if not trial&used and len(trial)==10:
                    break
            seeds[m] = str(start)
            used.update(trial)
        obj(q,seeds)
    extra = {tuple(W.make(int(s)+n,m).spec["old"]) for m,s in load(q).items() for n in range(10)}
    require(len(extra)==20 and not extra&(keys|{tuple(t["old"]) for t in cases("history")}),"offline")
    seal("draw",[p,q])
    print(len(possible),"eligible initial tables",len(keys),"new cases",flush=True)


if __name__=="__main__" and sys.argv[1]=="assemble":
    assemble(True)
else:
    W = runner.load_task(TASK)
    if __name__=="__main__":
        if sys.argv[1]=="freeze":
            freeze()
        elif sys.argv[1]=="draw":
            draw()
