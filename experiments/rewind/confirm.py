"""Record original claims before drawing paired one-field perturbations."""
from pathlib import Path
from collections import Counter
import base64
import gzip
import json
import random
import secrets
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import (accounts, actions, test_guard, dossier, digest, play, worker_run,
                 read, persist, encode, trigger, require, KEYS)

OUT=HERE/"confirmation"


def pack(path,obj):
    with path.open("xb") as f:
        f.write(gzip.compress(encode(obj).encode(),mtime=0))


def unpack(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def draw():
    def git(*args):
        return subprocess.check_output(["git","-C",HERE,*args],text=True).strip()
    assert not OUT.exists()
    assert not git("status","--porcelain","--","developers")
    for name in accounts():
        git("ls-files","--error-unmatch","developers/"+name+".json.gz")
    OUT.mkdir()
    persist(OUT/"draw.json",dict(commit=git("rev-parse","HEAD"),seed=secrets.randbits(63),
            time=time.time(),decks={name:dossier(name).get("closed") for name in accounts()}))


def old(k):
    check={tuple(c["params"]) for c in read(HERE/f"checks/{k}.json")}
    seen=set(check)
    for name in accounts():
        if name[0]!=k:
            continue
        for r in dossier(name)["ledger.json"].values():
            if r["charge"]==2 and r["state"]=="done":
                seen.update(tuple(r["body"][s]) for s in "ab")
    return check,seen


def extract(name,check):
    d=dossier(name)
    if "receipt.json" not in d:
        return dict(state="missing")
    c=d["receipt.json"]["body"]["claim"]
    if c is None:
        return dict(state="empty")
    try:
        require(type(c["id"]) is int,"id")
        r=d["ledger.json"][str(c["id"])]
        require(trigger(r),"not triggered")
        t=c["t"]
        require(type(t) is int and 0<=t<len(actions(r["b"])),"time")
        require(test_guard(c["guard"],base64.b64decode(r["b"]["tape"][t][0])),"false guard")
        for field in ("cause","alternative"):
            require(type(c[field]) is str and 1<=len(c[field].strip())<=800,field)
        pair=[r["body"][q] for q in "ab"]
        require(all(tuple(x) not in check for x in pair),"preflight")
    except (TypeError,IndexError,KeyError,ValueError) as e:
        return dict(state="invalid",reason=str(e))
    return dict(state="valid",claim=c,original=pair,prefix=actions(r["b"])[:t])


def candidates(k,entry,seen,runner):
    a,b=entry["original"]
    c=entry["claim"]
    rows=[]
    for i in range(10):
        if a[i]!=b[i]:
            continue
        for v in range(10):
            if v==a[i]:
                continue
            x,y=a.copy(),b.copy()
            x[i]=y[i]=v
            row=dict(index=i,value=v,pair=[x,y])
            rows.append(row)
            if tuple(x) in seen or tuple(y) in seen:
                row["layer"]="duplicate"
                continue
            result=runner(k,y,stop=c["t"])
            row["probe"]=result
            if result["image"] is None:
                row["layer"]="early"
            elif not test_guard(c["guard"],base64.b64decode(result["image"])):
                row["layer"]="X"
            elif entry["prefix"]==result["prefix"]:
                row["layer"]="F"
            else:
                row["layer"]="H"
    assert len(rows)==81
    return rows


def sample(replay=False,create=False):
    draw=read(OUT/"draw.json")
    rng=random.Random(draw["seed"])
    old_by_key={k:old(k) for k in KEYS}
    table={}
    for name in accounts():
        k=name[0]
        check,seen=old_by_key[k]
        entry=table[name]=extract(name,check)
        if entry["state"]!="valid":
            continue
        path=OUT/f"{name}-pool.json.gz"
        if create or replay:
            rows=candidates(k,entry,seen,worker_run)
            if create:
                pack(path,rows)
            assert rows==unpack(path)
        else:
            stored=unpack(path)
            probes={tuple(r["pair"][1]):r["probe"] for r in stored if "probe" in r}
            rows=candidates(k,entry,seen,lambda k,y,stop:probes[tuple(y)])
            assert rows==stored
        entry["pool"]=dict(Counter(r["layer"] for r in rows))
        deck=list(range(81))
        rng.shuffle(deck)
        pairs=entry["pairs"]=[dict(pair=entry["original"],layer="O")]
        for layer in "FHX":
            for n in [j for j in deck if rows[j]["layer"]==layer][:2]:
                row=rows[n]
                pairs.append(dict(pair=row["pair"],layer=layer,index=n))
                for p in row["pair"]:
                    assert tuple(p) not in seen
                    seen.add(tuple(p))
    dest=OUT/"sample.json"
    if create:
        persist(dest,table)
    assert table==read(dest)
    return table


def schedule(table):
    for name,entry in table.items():
        for i,row in enumerate(entry.get("pairs",[])):
            for q,p in zip("ab",row["pair"]):
                for policy in ("baseline","reference"):
                    for j in (0,1):
                        yield f"{name}-{i}-{q}{policy[0]}{j}",p,policy


def run(table):
    folder=OUT/"jobs"
    folder.mkdir(exist_ok=True)
    for key,p,policy in schedule(table):
        path=folder/(key+".json")
        if path.exists():
            continue
        v=dict(start=time.time(),p=p,driver=policy,charge=1)
        persist(path,v)
        try:
            v["result"]=play(key[0],p,policy)
        except Exception as e:
            v["error"]=repr(e)
        v["end"]=time.time()
        persist(path,v)


def rgb(record):
    return digest([r[0] for r in record["tape"]])


def job(n,i,q,j=0):
    return read(OUT/f"jobs/{n}-{i}-{q}{j}.json").get("result")


def assess(table):
    old_frames={k:set() for k in KEYS}
    for k in KEYS:
        old_frames[k].update(rgb(r["baseline"]) for r in read(HERE/f"checks/{k}.json"))
    for name in accounts():
        for r in dossier(name)["ledger.json"].values():
            if r["charge"]==2 and r["state"]=="done":
                old_frames[name[0]].update(rgb(r[q]) for q in "ab")
    gates={}
    for n,entry in table.items():
        frames=old_frames[n[0]]
        g=gates[n]=dict(state=entry["state"],pairs=[])
        for i,pair in enumerate(entry.get("pairs",[])):
            row={"layer":pair["layer"]}
            g["pairs"].append(row)
            res={}
            same=True
            for q in ("ab","bb","ar","br"):
                a,b=job(n,i,q),job(n,i,q,1)
                if not (a and b and a["tape"]==b["tape"] and a["row"]==b["row"]):
                    same=False
                res[q]=a
            if not same:
                row["status"]="error"
                continue
            images={rgb(res[q]) for q in ("ab","bb")}
            states=[res[q]["row"]["status"] for q in ("ab","bb","ar","br")]
            row["outcomes"]=states
            if len(images)!=2 or (i and images.intersection(frames)):
                status="duplicate"
            elif any(o not in ("won","lost") for o in states):
                status="runtime"
            elif states[2:]!=["won","won"]:
                status="unproven"
            elif states[0:2]!=["won","lost"]:
                status="no-trigger"
            else:
                status="eligible"
            frames.update(images)
            row["status"]=status
            row["actions"]=[actions(res[q]) for q in ("ab","bb")]
        eligible=[i for i,r in enumerate(g["pairs"]) if r["status"]=="eligible" and r["layer"]!="X"]
        g["numeric"]=0 in eligible and len(eligible)>=3
    return gates


if __name__=="__main__":
    op=sys.argv[1]
    if op=="draw":
        draw()
    if op=="sample":
        sample(create=True)
    if op=="run":
        table=sample()
        run(table)
        gates=assess(table)
        persist(OUT/"gates.json",gates)
        for n,g in gates.items():
            print(n,g["state"],g["numeric"],[(r["layer"],r["status"]) for r in g["pairs"]])
