"""Paired intervention on T18 probes, keeping the submitted programs unchanged."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from random import Random
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
REV = ROOT.parent/"revision"
sys.path.insert(0,str(REV))
from runner import (trial,ROLES,initialize,infer,check,load,dump,digest,write,
                    verify,valid,feedback)

N = 48
ORDERS = 512
ARMS = ("self","random","fixed")
CAPS = ("full","3","4","5")
FIXED = ("00001110","43434433")
TOOLS = "01234"


def read(t,c):
    check(c in CAPS,c)
    freq = dict.fromkeys(TOOLS,0)
    p = list(TOOLS)
    y = ""
    for x in t:
        j = p.index(x)
        y += str(j)
        freq[x] += 1
        if c!="full":
            freq[x] = min(freq[x],int(c))
        p.insert(0,p.pop(j))
        p.sort(key=freq.get,reverse=True)
    return y


def challenge(c):
    return [a*(int(c)+1)+b*int(c)+a*(11-2*int(c)) for a in TOOLS for b in TOOLS if a!=b]


def draw(seed):
    rng = Random(seed)
    accepted = []
    tries = 0
    while len(accepted)<N:
        tries += 1
        rows = tuple((t,read(t,"full")) for t in ("".join(rng.choices(TOOLS,k=8)) for _ in range(24)))
        if all(read(t,"3")==y for t,y in rows):
            check(all(read(t,c)==y for c in ("4","5") for t,y in rows),"lab equality")
            accepted.append(rows)
    return accepted,tries


def deps():
    paths = [ROOT/"protocol.md",ROOT/"run_trial.py",REV/"archive.json"]
    return {str(p.relative_to(ROOT.parent)):digest(p) for p in paths}


def inputs(create=False):
    start = verify(2)
    trial.lab_seeds()
    check(all(digest(REV/p)==d for p,d in load(REV/"archive.json").items()),"T18 source")
    check(tuple(v["tape"] for v in feedback("B"))==FIXED,"T18 fixed probes")
    f = R/"lock.json"
    if create:
        dump(f,dict(time=time.time_ns(),files=deps()))
    lock = load(f)
    check(start<lock["time"] and lock["files"]==deps(),"lock")
    f = R/"seeds.json"
    if create:
        lab,probes = secrets.randbits(63),secrets.randbits(63)
        dump(f,dict(time=time.time_ns(),lab=lab,probes=probes,tries=draw(lab)[1]))
    seeds = load(f)
    check(lock["time"]<seeds["time"] and seeds["lab"]!=seeds["probes"],"seeds")
    labs,tries = draw(seeds["lab"])
    check(tries==seeds["tries"],"rejections")
    rand = trial.draw(seeds["probes"],8,N*2)
    check(len(rand)==N*2 and all(valid(t,8) for t in rand),"random tests")
    return labs,rand


def labels():
    # 4 and 5 share the full histories. Every visible row is checked.
    return {f"{r}-{i}-{c}-{arm}":(r,i,c,arm) for r in ROLES for i in range(N)
            for c in ("full","3") for arm in ARMS}


def answer(stage,rand,j):
    out = {}
    for key,(_,i,c,arm) in labels().items():
        t = dict(self=stage[key]["test"],random=rand[2*i+j],fixed=FIXED[j])[arm]
        check(valid(t,8),key)
        y = read(t,c)
        if c=="full":
            check(read(t,"4")==read(t,"5")==y,key)
        out[key] = [t,y]
    return out


def pack(name,data,create):
    p = R/(name+".json.gz")
    lock = R/(name+".lock.json")
    if create:
        body = json.dumps(data,separators=(",",":"),ensure_ascii=False).encode()
        write(p,gzip.compress(body,mtime=0))
        dump(lock,dict(time=time.time_ns(),hash=digest(p)))
    item = load(lock)
    check(item["hash"]==digest(p),name)
    frozen = json.loads(gzip.decompress(p.read_bytes()))
    if data is not None:
        check(data==frozen,name)
    return frozen,item["time"]


def orders(stamp,create):
    f = R/"orders.json"
    if create:
        dump(f,dict(time=time.time_ns(),seed=secrets.randbits(63)))
    d = load(f)
    check(stamp<d["time"],"order draw")
    tapes = trial.draw(d["seed"],12,ORDERS)
    check(len(tapes)==ORDERS and all(valid(t,12) for t in tapes),"orders")
    return tapes+sum([challenge(c) for c in CAPS[1:]],[]),d["time"]

def run(jobs,create):
    labs,rand = inputs(create)
    keys = labels()
    rows = {key:labs[i] for key,(_,i,_,_) in keys.items()}
    tasks = {}
    with ProcessPoolExecutor(max_workers=jobs,initializer=initialize) as pool:
        for j in range(3):
            # Each program is a pure function of its input. Reuse identical calls within this stage.
            args = {key:((i,"blind",r+"1"),rows[key]) for key,(r,i,_,_) in keys.items()}
            unique = dict.fromkeys(args.values())
            values = dict(zip(unique,pool.map(infer,unique),strict=True))
            stage = {key:values[v] for key,v in args.items()}
            _,stamp = pack(f"phase{j}",stage,create)
            errors = sum(d["status"]!="ok" for d in stage.values())
            print("phase",j,len(unique),"distinct calls",errors,"errors",flush=True)
            for key,d in stage.items():
                if d["status"]=="ok":
                    tasks[f"{j}-{key}"] = (key[0]+"1",trial.encoded(d["primary"]))
            if j<2:
                answers = answer(stage,rand,j)
                pack(f"answers{j}",answers,create)
                rows = {key:v+(tuple(answers[key]),) for key,v in rows.items()}
        tapes,_ = orders(stamp,create)
        pred = dict.fromkeys(tasks.values())
        args = ((r,m,tapes) for r,m in pred)
        values = dict(zip(pred,pool.map(trial.heldout,args),strict=True))
        pack("predictions",{k:values[v] for k,v in tasks.items()},create)
        print(len(pred),"distinct models",sum(not valid(p,12*len(tapes)) for p in values.values()),"errors")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("rerun","collect"),nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.jobs,args.action=="collect")
