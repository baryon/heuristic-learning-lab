"""Offline conservation and replay. Use --generators on Linux x86-64 to re-run archived inputs."""
import gzip, json, os, random, sys, tempfile
from pathlib import Path
from records import digest, lab, load, data, contents
from bench import Bench

def plain(obj):
    return json.loads(json.dumps(obj))

def guards(files):
    tests=0
    for name,v in files.items():
        assert v["sha"]==digest(v["text"].encode())
        if "/calls/" in "/"+name and name.endswith(".txt"):
            assert json.loads(v["text"].splitlines()[0])["blocked"]==[1,13]
            tests+=1
    return tests

def audit(name,t,bench):
    f=load(name)
    cfg=contents(f,"config")
    for fname in ("program.py","judge.py"):
        assert f[fname]["text"]==(lab/"tasks"/t/fname).read_text()
    for fname in ("go.py","bench.py","cell.py"):
        assert f[fname]["text"]==(lab/"host"/fname).read_text()
    assert f["log/b0/in"]["text"].strip()=="PACK"
    assert f["pack"]["text"] in f["log/b0/out"]["text"]
    n=sum(k.endswith(".intent") for k in f)
    calls=sum(k.startswith("log/b") and k.endswith("/in") for k in f)
    assert n<=cfg["pairs"] and calls<=cfg["calls"]
    assert sum(len(v["text"].encode()) for k,v in f.items() if k.endswith(("/in","/out")))<=cfg["bytes"]
    batches={}
    steps=0
    for i in range(1,n+1):
        h=contents(f,f"log/{i}.intent")
        r=contents(f,f"log/{i}.result")
        x=contents(f,f"log/{i}.pair")
        b=h["batch"]
        assert f[f"log/b{b}/in"]["time"]<=h["at"]<=r["begin"]<=r["end"]
        req=f[f"log/b{b}/in"]["text"].strip("\n")
        line,_,src=req.partition("\n")
        assert line.split(maxsplit=2)[2]==h["expect"] and digest(src.encode())==h["digest"]
        seeds,pairs=batches.setdefault(b,([],[]))
        seeds.append(h["seed"])
        pairs.append(x)
        assert plain(bench.check(x))==r["results"],(name,i)
        steps+=sum(e["steps"] for e in r["results"])
    assert steps<=4176
    cnt=guards(f)
    for b,(seeds,pairs) in batches.items():
        assert seeds==list(range(len(pairs)))
        assert f[f"log/b{b}/in"]["text"].split()[1]==str(len(pairs))
        if "--generators" in sys.argv:
            from go import generate
            src=f[f"log/b{b}/in"]["text"].strip("\n").partition("\n")[2]
            with tempfile.TemporaryDirectory() as d:
                try: actual=generate(Path(d),src,seeds)
                except Exception as exc: actual=[str(exc)[:150]]*len(seeds)
                assert actual==pairs,(name,b,"generator")
    print(name,calls,n,steps,cnt,flush=True)
    return n,steps,cnt

def review_inputs(plan):
    d=json.loads((data/"draw.json").read_text())
    rng=random.Random(d["seed"])
    codes=iter(rng.sample(range(100,999),36))
    rows=[]
    fresh=json.loads(gzip.decompress((data/"fresh.json.gz").read_bytes()))
    for p in plan:
        f=load(p["name"])
        if "final.json" not in f: continue
        for i,x in enumerate(contents(f,"final.json")["claims"]):
            rows.append(dict(name=p["name"],task=p["task"],index=i,code="e"+str(next(codes)),
                             seeds=rng.sample(range(1000,1000000),3)))
    rng.shuffle(rows)
    assert rows==d["rows"]
    for row in rows:
        f=load(row["name"])
        code=row["code"]
        cases=contents(load("rev"+row["task"]),"desk/cases.json")
        x=contents(f,"final.json")["claims"][row["index"]]
        j=x["id"]
        h=contents(f,f"log/{j}.intent")
        req=f[f"log/b{h['batch']}/in"]["text"].strip("\n")
        src=req.partition("\n")[2]
        seeds=[h["seed"],*row["seeds"]]
        from bench import generator
        log=fresh[code]
        assert log["calls/00.py"]==generator(src,seeds)
        assert json.loads(log["calls/00.txt"].splitlines()[0])["blocked"]==[1,13]
        assert cases[code]["claim"]=={k:v for k,v in x.items() if k!="id"}
        if "--generators" in sys.argv:
            from go import generate
            with tempfile.TemporaryDirectory() as t:
                try: pairs=generate(Path(t),src,seeds)
                except Exception as exc: pairs=[str(exc)[:120]]*4
                assert pairs==[q["pair"] for q in cases[code]["inputs"]],code
    return len(rows)

def validate():
    for k in ("preparation","submissions","verdicts","locked","draw"):
        for line in (lab/(k+".sha256")).read_text().splitlines():
            sha,p=line.split()
            assert digest(((data if k in ("locked","draw") else lab)/p).read_bytes())==sha
    plan=json.loads((data/"order.json").read_text())
    rng=random.Random(json.loads((data/"seed").read_text()))
    groups=[(t,r,a) for t in "LC" for r in range(1,4) for a in range(3)]
    rng.shuffle(groups)
    assert plan==[dict(name="u"+str(i),task=t,rep=r,arm=a) for i,(t,r,a) in zip(rng.sample(range(100,1000),18),groups)]
    bench={t:Bench(lab/"tasks"/t) for t in "CL"}
    count=sum(guards(load(n)) for n in ["author","chL","chC","revL","revC"])
    attempts=steps=0
    for p in plan:
        name=p["name"]
        if p["arm"]==1:
            reader=load("r"+name)
            count+=guards(reader)
            assert reader["desk/interpretation.md"]["text"] in load(name)["pack"]["text"]
        n,c,g=audit(name,p["task"],bench[p["task"]])
        attempts+=n
        steps+=c
        count+=g
    for t in "LC":
        f=load("rev"+t)
        assert f["desk/seal.txt"]["text"].strip()==f["desk/verdict.json"]["sha"]
        cases=contents(f,"desk/cases.json")
        review=contents(f,"desk/replay.json")
        verdict=contents(f,"desk/verdict.json")
        assert set(cases)==set(review)==set(verdict)
        for code,case in cases.items():
            assert len(review[code])==len(case["inputs"])==4
            for i,row in enumerate(case["inputs"]):
                assert plain(bench[t].check(row["pair"]))==review[code][i]["results"]
    count+=review_inputs(plan)
    print("attempts",attempts,"steps",steps,"worker probes",count)
if __name__=="__main__": validate()
