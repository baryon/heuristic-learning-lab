"""Seal T44 and fit the random waiting control to retired T43 paths."""
from pathlib import Path
import sys
import json
import time
HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"probe"
sys.path.insert(0,str(OLD))
import score43 as prev
from plan43 import (REPO,prior,runner,keep,obj,sha,load,require,encode,pool,random,
                    secrets,math,hashlib,itertools,shutil,tempfile,lru_cache,N,LIMIT,MODES,t42)
from trials43 import save,read,compare,evidence
sys.path.insert(0,str(HERE))
ARMS = "IVTSW"
TASK = HERE/"task"
NAME = "play-paper-timing"
DEPLOY = REPO/".agents/skills"/NAME
CHUNK = 50


def source(a):
    return HERE/"S.py" if a=="S" else prev.source(a)


def assemble(write=False):
    for line in (HERE/"baseline.sha256").read_text().splitlines():
        h,p = line.split()
        require(sha(HERE/p)==h,p)
    info = load(OLD/"task/task.json")
    info.update(id="paper-timing",title="纸镇夜灯验证时机")
    files = {source("S"):source("V").read_bytes()+b"\n"+(HERE/"stable.py").read_bytes(),
             TASK/"judge.py":(OLD/"task/judge.py").read_bytes(),
             TASK/"task.json":(json.dumps(info,ensure_ascii=False,indent=2)+"\n").encode()}
    for p,body in files.items():
        if write:
            keep(p,body)
        require(p.read_bytes()==body,p)


def opportunities(v):
    """All legal decision dates along the untouched V path. No hidden case inputs."""
    old = v["actions"][0][0][1] if v["actions"] else None
    out,seen = [],set()
    checked = False
    stable = 0
    for t,(a,why) in enumerate(v["actions"]):
        if a[3]!=2:
            seen.clear()
            checked,stable = False,0
            continue
        j,p = a[0],a[8]
        k,z = v["obs"][t-1]
        prior_act = v["actions"][t-1][0]
        checked = checked or prior_act[4]=="recheck"
        if not seen or p!=prior_act[8]:
            stable = 0
        elif k not in seen:
            stable += 1
        seen.add(k)
        if checked and a[4]=="test" and a[1]!=p and p[j]==old[j]:
            gaps = [(abs(p[i]-old[i]),-i) for i in range(49) if i not in seen and p[i]!=old[i]]
            if gaps:
                out.append(dict(t=t,k=-max(gaps)[1],default=j,stable=stable,
                                wait=t-out[0]["t"] if out else 0))
    return out


def calibrate(write=False):
    prev.seal("IV")
    counts = [[0,0] for i in range(LIMIT)]
    paths = read(prev.path("X","V"))
    for v in paths:
        require(not v["error"],"retired control")
        for o in opportunities(v):
            cell = counts[o["wait"]]
            cell[1] += 1
            if o["stable"]>=2:
                cell[0] += 1
                break
    total = [sum(x) for x in zip(*counts)]
    result = dict(counts=counts,pooled=total,probabilities=[v if v[1] else total for v in counts])
    p = HERE/"hazards.json"
    if write:
        obj(p,result)
    require(load(p)==result,"T43 calibration")
    return result["probabilities"]


def select(ops,a,coins=None):
    if a=="T":
        return ops[0] if ops else None
    if a=="S":
        return next((o for o in ops if o["stable"]>=2),None)
    if a=="W":
        return next((o for o in ops if coins[o["wait"]]),None)
    return None


def coin_tape(seed,rates):
    rng = random.Random("T44-timing-"+str(seed))
    return [rng.randrange(den)<num for num,den in rates]


def freeze():
    prev.freeze()
    assemble()
    calibrate()
    files = [HERE/k for k in ("protocol.md","decision.md","baseline.sha256","plan44.py","S.py","stable.py",
             "task/judge.py","task/task.json","hazards.json","trials44.py","score44.py","test44.py")]
    files += [OLD/k for k in ("seals/design.json","seals/draw.json","seals/IV.json")]
    seal("design",files)


def devices():
    return load(HERE/"devices.json")


@lru_cache(None)
def known():
    prev.seal("draw")
    used = prev.known().copy()
    used.update(tuple(d["old"]) for d in prev.devices())
    for m,seed in load(OLD/"offline-cases.json").items():
        used.update(tuple(prev.W.make(int(seed)+i,m).spec["old"]) for i in range(10))
    return used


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
    f = HERE/"coins.json"
    coins = [coin_tape(d["seed"],load(HERE/"hazards.json")["probabilities"]) for d in rows]
    if not check:
        obj(f,coins)
    require(load(f)==coins,"coin tapes")
    seal("draw",[p,q,f])
    print(len(population),"eligible",len(rows),"new",len(extra),"acceptance",flush=True)


if __name__=="__main__" and sys.argv[1]=="assemble":
    assemble(True)
    calibrate(True)
else:
    W = runner.load_task(TASK)
    if __name__=="__main__":
        if sys.argv[1]=="freeze":
            freeze()
        elif sys.argv[1]=="draw":
            draw()
