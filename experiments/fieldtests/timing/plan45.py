"""Seal one timing policy, two waiting laws and exclusions before drawing."""
from pathlib import Path
import json,sys,time,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from history45 import HERE,old,make,tape
from plan44 import (REPO,prior,runner,keep,obj,sha,load,require,encode,pool,random,
                    secrets,math,hashlib,itertools,shutil,tempfile,lru_cache,N,LIMIT,MODES,t42,
                    prev,save,read,compare,evidence,opportunities,CHUNK)
TASK=HERE/"task"
NAME="play-paper-window"
DEPLOY=REPO/".agents/skills"/NAME
ARMS="IVTSPWO"
W=runner.load_task(TASK)
sys.path.insert(0,str(HERE))
sys.path.insert(1,str(HERE.parent/"host"))
from records import load as dossier,contents,data

def source(a):
    return HERE/"P.py" if a=="P" else old.source(a)

@lru_cache(None)
def fire():
    ns={}
    exec((HERE/"candidate.py").read_text(),ns)
    return ns["fire"]

def pick(history,g,ops):
    return next((o for o in ops if fire()(history[:o["t"]+1],g,o["k"])),None)

def select(ops,a,coins,v,d):
    if a=="P":
        return pick(tape(v),d["goals"],ops)
    if a in ("W","O"):
        return old.select(ops,"W",coins[a])
    return old.select(ops,a)

def assemble(write=False):
    body=source("V").read_bytes()+b"\n"+(HERE/"adapter.py").read_bytes()+b"\n"+(HERE/"candidate.py").read_bytes()
    if write: keep(source("P"),body)
    require(body==source("P").read_bytes(),"adapter")
    require((TASK/"judge.py").read_bytes()==(old.TASK/"judge.py").read_bytes(),"judge")
    require((HERE/"history.gz").read_bytes()==make(),"retired trajectories")

def calibrate(write=False):
    counts=[[0,0] for _ in range(LIMIT)]
    for r in json.loads(gzip.decompress((HERE/"history.gz").read_bytes())):
        for t,k in r["offers"]:
            cell=counts[t-r["offers"][0][0]]
            cell[1]+=1
            if fire()(r["history"][:t+1],r["goals"],k):
                cell[0]+=1
                break
    total=[sum(x) for x in zip(*counts)]
    vals=dict(counts=counts,pooled=total,probabilities=[v if v[1] else total for v in counts],
              original=old.calibrate())
    if write: obj(HERE/"hazards.json",vals)
    require(load(HERE/"hazards.json")==vals,"calibration")
    return vals

def devices():
    return load(HERE/"devices.json")

@lru_cache(None)
def retired():
    j={}
    exec((HERE.parent/"tasks/L/judge.py").read_text(),j)
    seen=set()
    def add(pair):
        if isinstance(pair,list):
            for s in pair:
                if isinstance(s,dict) and "p" in s and "q" in s:
                    try: seen.add(tuple(j["table"](j["band"](*s["p"]),j["band"](*s["q"]))))
                    except (TypeError,ValueError): pass
    add(load(HERE.parent/"tasks/L/examples.json"))
    add([dict(p=[4,4,2],q=[8,5,3])])
    for p in load(data/"order.json"):
        if p["task"]=="L":
            f=dossier(p["name"])
            for k in f:
                if k.endswith(".pair"): add(contents(f,k))
    for x in contents(dossier("revL"),"desk/cases.json").values():
        for r in x["inputs"]: add(r["pair"])
    return seen

@lru_cache(None)
def known():
    old.seal("draw")
    used=old.known().copy()|retired()
    used.update(tuple(d["old"]) for d in old.devices())
    for m,seed in load(old.HERE/"offline-cases.json").items():
        used.update(tuple(W.make(int(seed)+i,m).spec["old"]) for i in range(10))
    return used

def freeze():
    old.seal("design")
    assemble()
    calibrate()
    files=[HERE/p for p in ("protocol.md","decision.md","candidate.py","adapter.py","history45.py","base.py",
        "plan45.py","trials45.py","score45.py","release45.py","P.py","history.gz","hazards.json","author.json.gz",
        "task/task.json","task/judge.py")]
    files.extend([old.HERE/"seals/design.json",old.HERE/"seals/draw.json",HERE.parent/"verdicts.sha256",
        HERE.parent/"submissions.sha256",old.HERE/"hazards.json",old.HERE/"score44.py"])
    seal("design",files)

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
    rates=load(HERE/"hazards.json")
    coins=[dict(W=old.coin_tape(d["seed"],rates["probabilities"]),
                O=old.coin_tape(d["seed"],rates["original"])) for d in rows]
    if not check: obj(f,coins)
    require(load(f)==coins,"coin tapes")
    seal("draw",[p,q,f])
    print(len(retired()),"A",len(population),"eligible",len(rows),"new",len(extra),"acceptance",
          "overlap",len(keys & known()),len(extra & known()),len(extra & keys),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="assemble":
        assemble(True)
        print(calibrate(True)["pooled"])
    elif sys.argv[1]=="freeze": freeze()
    elif sys.argv[1]=="draw": draw()
