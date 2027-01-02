"""Compute per-development totals and paired contrasts after locked blind decisions."""
import csv, datetime, gzip, json, statistics, sys
from collections import Counter
from records import lab,data,digest,load,contents,save
from bench import short

def stamp(t):
    return datetime.datetime.fromtimestamp(t,datetime.timezone(datetime.timedelta(hours=9))).isoformat()

def table(name,rows):
    with (lab/name).open("w",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def inventory():
    rows=[]
    for p in sorted((data/"roles").glob("*.json.gz")):
        name=p.name.split(".")[0]
        f=load(name)
        inputs=[i for i in f if i.startswith("log/b") and i.endswith("/in") or i.startswith("calls/") and i.endswith(".py")]
        outputs=[i for i in f if i.startswith("log/b") and i.endswith("/out") or i.startswith("calls/") and i.endswith(".txt")]
        material=[i for i in f if i=="pack" or i.startswith("desk/") and i in ("desk/program.py","desk/brief","desk/contract.md","desk/judge.py","desk/bench.py","desk/review.py","desk/cases.json")]
        if name=="author": material=["desk/brief"]
        rows.append(dict(role=name,start=stamp(min(f[i]["time"] for i in inputs)),
            end=stamp(max(f[i]["time"] for i in outputs)),calls=len(inputs),
            rx=sum(len(f[i]["text"].encode()) for i in inputs),tx=sum(len(f[i]["text"].encode()) for i in outputs),
            materials=" ".join(material),invitation=f["invitation"]["sha"],archive=digest(p.read_bytes())))
    table("inventory.csv",rows)

def tally():
    plan=json.loads((data/"order.json").read_text())
    draw=json.loads((data/"draw.json").read_text())["rows"]
    sources=json.loads((data/"source.json").read_text())
    reviews={t:load("rev"+t) for t in "CL"}
    rows,claims,allpairs,examples=[],[],[],{}
    for p in plan:
        t,name=p["task"],p["name"]
        f=load(name)
        rev=reviews[t]
        n=sum(k.endswith(".intent") for k in f)
        calls=sum(k.endswith("/in") and k.startswith("log/b") for k in f)
        attempt=[]
        dev=0
        for i in range(1,n+1):
            m=contents(f,f"log/{i}.intent")
            result=contents(f,f"log/{i}.result")
            es=result["results"]
            invalid=not es or any(e["scope"]=="invalid" for e in es)
            raw=not invalid and len(es)==2 and es[0]["win"] and not es[1]["win"]
            item=dict(name=name,id=i,seed=m["seed"],batch=m["batch"],scope_win_hits=" ".join(map(short,es)),
                invalid=int(invalid),contrast=int(raw),episodes=len(es),
                steps=sum(e["steps"] for e in es),loss=sum(not e.get("win",True) and e["scope"]!="invalid" for e in es),
                pre=stamp(m["at"]),begin=stamp(result["begin"]),end=stamp(result["end"]),sha=m["digest"])
            attempt.append(item)
            dev+=result["end"]-result["begin"]
        allpairs+=attempt
        groups={s:set() for s in ("core","extra","known","open","hidden")}
        settled=f["final.json"]["time"] if "final.json" in f else f[f"log/b{calls-1}/out"]["time"]
        start=f["log/b0/in"]["time"]
        duration=settled-start
        counters=Counter()
        first=[];new=[]
        for match in draw:
            if match["name"]!=name: continue
            code=match["code"]
            claim=contents(f,"final.json")["claims"][match["index"]]
            j=claim["id"]
            v=contents(rev,"desk/verdict.json")[code]
            src=sources[code]
            sc,k=v["scope"],v["cluster"]
            status=v["status"]
            counters[status]+=1
            if status=="stable":
                assert sc in ("core","extra") and len(set(v["fresh"]))>=2
                first.append(j)
                groups[src["label"]].add((sc,k))
                if src["label"]!="known":
                    groups[sc].add(k)
                    if sc=="core": new.append(j)
            claims.append(dict(task=t,code=code,name=name,id=j,submitted=stamp(settled),scope=sc,status=status,cluster=k,
                fresh=" ".join(map(str,v["fresh"])),source=src["label"],key=src["key"],reason=src["why"],decision=v["why"]))
            examples[code]=dict(task=t,name=name,id=j,intent=contents(f,f"log/{j}.intent"),pair=contents(f,f"log/{j}.pair"),
                                results=contents(f,f"log/{j}.result")["results"],claim=claim)
        if p["arm"]==1:
            reader=load("r"+name)
            duration+=reader["calls/01.txt"]["time"]-reader["calls/00.py"]["time"]
            calls+=2
        count=lambda col:sum(r[col] for r in attempt)
        rows.append(dict(**p,core=len(groups["core"]),extra=len(groups["extra"]),known=len(groups["known"]),
            hidden=len(groups["hidden"]),open=len(groups["open"]),stable=counters["stable"],single=counters["single"],
            reject=counters["reject"],uncertain=counters["uncertain"],first=min(first,default=""),first_core_new=min(new,default=""),
            attempts=n,invalid=count("invalid"),contrasts=count("contrast"),loss=count("loss"),episodes=count("episodes"),
            steps=count("steps"),calls=calls,elapsed_s=round(duration,3),judge_s=round(dev,4),submitted=stamp(settled)))
        if "final.json" not in f:
            for col in ("core","extra","known","hidden","open","stable","single","reject","uncertain"):
                rows[-1][col]=None
    table("attempts.csv",allpairs)
    table("developments.csv",rows)
    if claims: table("decisions.csv",sorted(claims,key=lambda r:r["submitted"]))
    (data/"examples.json.gz").write_bytes(gzip.compress(json.dumps(examples,ensure_ascii=False).encode(),mtime=0))
    def diff(a,b):
        return None if a is None or b is None else a-b
    diffs=[]
    for t in "LC":
        for rep in (1,2,3):
            a,b,c=sorted([r for r in rows if r["task"]==t and r["rep"]==rep],key=lambda r:r["arm"])
            diffs.append(dict(task=t,rep=rep,A0=a["core"],A1=b["core"],A2=c["core"],
                              main=diff(c["core"],a["core"]),reader=diff(b["core"],a["core"]),extra=diff(c["extra"],a["extra"])))
    table("contrasts.csv",diffs)
    for t in ("L","C","LC"):
        print(t,{col:statistics.mean(statistics.mean(r[col] for r in diffs if r["task"]==task and r[col]!=None) for task in t) for col in ("main","reader","extra")})
    print("zero core",sum(r["core"]==0 for r in rows))
    print({col:sum(r[col] for r in rows if r[col]!=None) for col in list(rows[0])[4:] if col not in ("first","first_core_new","submitted")})
if __name__=="__main__":
    inventory()
    tally()
