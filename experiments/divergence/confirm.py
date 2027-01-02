"""Draw only after both task pairs have been archived. No hidden challenge set."""
from pathlib import Path
import gzip
import json
import random
import secrets
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import read, persist, digest, encode, validate, require, trigger, play
from desk import archive,save


def dossier(name):
    path=HERE/"developers"/(name+".json.gz")
    return {key:json.loads(body) if key.endswith(".json") else body
            for key,body in json.loads(gzip.decompress(path.read_bytes())).items()}


def collect(pool):
    for name in sorted(read(HERE/"allocation.json")):
        archive(pool,name,HERE/"developers")
        r=dossier(name)
        receipt=r["receipt.json"]
        require(digest(receipt["body"])==receipt["sha"]==r["closed"],"receipt")
        (HERE/"developers"/(name+".md")).write_text("\n".join(line.rstrip()
            for line in receipt["body"]["report"].rstrip().splitlines())+"\n")


def claims():
    for name in sorted(read(HERE/"allocation.json")):
        d=dossier(name)
        items=d.get("ledger.json",{})
        for j,c in enumerate(d["receipt.json"]["body"]["claims"]):
            yield name+"-"+str(j+1),items.get(str(c.get("id"))),c


def draw(out):
    assert not out.exists()
    def git(*cmd):
        return subprocess.check_output(["git","-C",HERE,*cmd],text=True).strip()
    assert not git("status","--porcelain","--","developers")
    for name in read(HERE/"allocation.json"):
        git("ls-files","--error-unmatch","developers/"+name+".json.gz")
    out.mkdir()
    persist(out/"draw.json",dict(commit=git("rev-parse","HEAD"),time=time.time(),
            seed=secrets.randbits(63),decks={name:dossier(name)["closed"] for name in read(HERE/"allocation.json")}))


def expand(out):
    key=read(out/"draw.json")
    rng=random.Random(key["seed"])
    data={}
    for label,record,c in claims():
        row=data[label]={"claim":c,"pairs":[]}
        try:
            require(int(label[-1])<=2 and record and trigger(record),"trigger")
            require(type(c["id"]) is int and c["id"]==record["body"]["id"],"id")
            m=record["body"]
            a,b=m["a"],m["b"]
            fields=c["vary"]
            require(type(fields) is list and len(fields)>=3 and
                    all(type(i) is int and 0<=i<10 and a[i]==b[i] for i in fields)
                    and len(set(fields))==len(fields),"vary")
            row["pairs"].append([a,b])
            for j in range(3):
                p,q=a.copy(),b.copy()
                for i in sorted(fields):
                    p[i]=q[i]=(a[i]+rng.randrange(1,10))%10
                row["pairs"].append([p,q])
        except (ValueError,KeyError,TypeError) as e:
            row["error"]=str(e)
    return data


def batches(data):
    for label,entry in data.items():
        for j,pair in enumerate(entry["pairs"]):
            for i,s in enumerate(pair):
                for driver in ("baseline","reference"):
                    for rep in (0,1):
                        yield f"{label}-{j}-{'ab'[i]}{driver[0]}{rep}",s,driver


def run(out):
    cases=expand(out)
    target=out/"inputs.json"
    if target.exists():
        assert cases==read(target)
    else:
        persist(target,cases)
    for name,s,driver in batches(cases):
        dest=out/(name+".json")
        if dest.exists():
            continue
        item={"p":s,"program":driver,"at":time.time(),"charge":1}
        persist(dest,item)
        try:
            item.update(result=play(name[0],s,driver))
        except Exception as exc:
            item.update(error=repr(exc))
        persist(dest,dict(**item,end=time.time()))


def frames(record):
    return [t[0] for t in record["tape"]]


def physical(record):
    return digest(frames(record))


def actions(record):
    return [t[1] for t in record["tape"]]


def first(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),None)


def assess(out):
    stored=read(out/"inputs.json")
    assert stored==expand(out)
    result={}
    for k in "SM":
        old=set()
        shown=set()
        check=read(HERE/f"checks/{k}.json")
        index=read(HERE/"checks/index.json")[k]["example"]
        shown.add(physical(check[index]["baseline"]))
        for row in check:
            old.add(physical(row["baseline"]))
        for j in "01":
            for record in dossier(k+j).get("ledger.json",{}).values():
                if record["state"]=="done":
                    old.update(physical(record[q]) for q in "ab")
        for name,claim in sorted(stored.items()):
            if name[0]!=k:continue
            entry=result[name]=dict(pairs=[],error=claim.get("error"))
            for i,pair in enumerate(claim["pairs"]):
                all_runs={}
                same=True
                for q in ("ab","bb","ar","br"):
                    attempts=[read(out/f"{name}-{i}-{q}{j}.json").get("result") for j in range(2)]
                    same=bool(same and all(attempts) and attempts[0]["row"]==attempts[1]["row"]
                              and attempts[0]["tape"]==attempts[1]["tape"])
                    all_runs[q]=attempts[0]
                if not same:
                    entry["pairs"].append(dict(status="error"))
                    continue
                a,b=all_runs["ab"],all_runs["bb"]
                statuses={q:r["row"]["status"] for q,r in all_runs.items()}
                tapes={physical(a),physical(b)}
                if len(tapes)!=2 or tapes.intersection(old if i else shown):
                    status="duplicate"
                elif any(t not in ("won","lost") for t in statuses.values()):
                    status="runtime"
                elif statuses["ar"]!="won" or statuses["br"]!="won":
                    status="unproven"
                elif statuses["ab"]!="won" or statuses["bb"]!="lost":
                    status="did-not-transfer"
                else:
                    status="eligible"
                old.update(tapes)
                entry["pairs"].append(dict(status=status,outcomes=statuses,
                          first_rgb=first(frames(a),frames(b)),first_action=first(actions(a),actions(b)),
                          changed=[j for j,(u,v) in enumerate(zip(*pair)) if u!=v],rgb=[physical(a),physical(b)],
                          decisions=[actions(a),actions(b)]))
            eligible=[i for i,row in enumerate(entry["pairs"]) if row["status"]=="eligible"]
            entry["numeric"]=len(eligible)>=3 and 0 in eligible
    return result


if __name__=="__main__":
    op=sys.argv[1]
    if op=="collect":collect(Path(sys.argv[2]))
    out=HERE/"confirmations"
    if op=="draw":draw(out)
    if op=="run":
        run(out)
        persist(HERE/"gates.json",assess(out))
