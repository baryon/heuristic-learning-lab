"""Verify split identities, frozen decisions, every observed frame and release. --full replays policies."""
from pathlib import Path
import ast
import difflib
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def audit_source(i,v,full):
    x = load(journal(i,v))
    a,n = v
    old = load(journal(i,a+"0")) if n=="1" else {}
    require(x["assigned"]==load(ROOT/"assignment.json")["slots"][i][a],"developer")
    require(x["submitted"]["files"]==listing(source(i,v)),"version identity")
    require(x["plan"]["plan"]==sha(source(i,v)/"plan.md"),"proposal")
    require(record(i+"-packets")<x["started"]<x["plan"]["time"]<x["submitted"]["time"]
            <record(i+"-"+v)<record(i+"-round"+n)<record(i+"-train-"+v),"ordering")
    if old:
        require(x["started"]==load(folder(i)/"returned.json")[a]["time"],"response")
        diff = difflib.unified_diff(policy(i,a+"0").read_text().splitlines(),policy(i,v).read_text().splitlines(),
                                    fromfile=a+"0",tofile=v,n=0,lineterm="")
        require((folder(i)/"changes"/(a+".patch")).read_text()=="\n".join(diff)+"\n","patch")
    m = meta(i,v)
    wall = old.get("wall",0)+(x["submitted"]["time"]-x["started"])/1e9
    units = old.get("units",0)+m["visits"]+m["sim_steps"]
    size = resources(i,v)
    require(wall==x["wall"] and units==x["units"] and size==x["package"],"resource accounting")
    require(x["qualified"]==(wall<=1200 and units<=3000000 and bool(size["package"])),"budget")
    if m["route"]!="code":
        y = source(i,v)
        weights = next(ast.literal_eval(node.value) for node in ast.parse(policy(i,v).read_text()).body
                       if isinstance(node,ast.Assign) and getattr(node.targets[0],"id","")=="WEIGHTS")
        require(json.loads(json.dumps(weights))==load(y/"weights.json"),"literal")
        if full:
            with tempfile.TemporaryDirectory() as tmp:
                z = Path(tmp)/n
                shutil.copytree(y,z)
                shutil.copyfile(ROOT/"history.json",z.parent/"history.json")
                for f in ("curve.json","weights.json"):
                    (z/f).unlink()
                subprocess.run([sys.executable,"-B","train.py"],cwd=z,check=True,timeout=1200)
                for f in ("curve.json","weights.json"):
                    require(sha(z/f)==sha(y/f),"training")


def audit_game(v,spec,r):
    m,s,k = spec
    b = Channel(v).make(s,m)
    require(b.case_id==k and r["variant"]==m,"pair")
    if not r["ok"]:
        require(not any(r[x] for x in ("exact","unseen","score","controlled","correct")),"error scored")
        return
    require(len(r["decisions"])==r["steps"]==len(r["us"])==8 and r["mode"]=="seccomp","steps")
    h = hashlib.sha256()
    exact = []
    contradicted = surprise = 0
    for ix,(action,reason) in enumerate(r["decisions"]):
        h.update(b.image()+json.dumps([action,reason],sort_keys=True,ensure_ascii=True).encode()+b"\n")
        pred = action[1]
        contradicted += sum(pred[j]!=b.table[j] for j in b.exposed)
        exact.append(list(b.table)==pred)
        b.step(action)
        if ix<7:
            j = b.exposed[-1]
            surprise += pred[j]!=b.table[j]
    require(r["trace"]==h.hexdigest() and r["status"]==b.status and r["score"]==b.score,"trace")
    require(r["visible"]==[[j,b.table[j]] for j in b.exposed],"observations")
    require(r["exact"]==exact[-1] and r["correct"]==sum(a==b_ for a,b_ in zip(pred,b.table)),"prediction")
    require(r["unseen"]==sum(pred[j]==b.table[j] for j in set(range(49))-set(b.exposed)),"held out")
    require(r["controlled"]==J.hits(b.table,b.goals,action[2]),"control")
    require(r["falsified"]==surprise and r["contradictory"]==contradicted,"conflicts")
    require(r["stable"]==next((n for n in range(8) if all(exact[n:])),None),"discovery time")


def audit(i,full):
    with tempfile.TemporaryDirectory() as tmp:
        require({a:packet(Path(tmp),i,a) for a in ARMS}==load(folder(i)/"packets.json"),"developer packets")
    require(record("design")<record(i+"-train-draw")<record(i+"-packets"),"training draw")
    for a in ARMS:
        ack = load(folder(i)/"returned.json")[a]
        require(ack["sha"]==hashlib.sha256(encode(feedback(i,a))).hexdigest(),"feedback")
        require(record(i+"-train-"+a+"0")<ack["time"]<=record(i+"-returned"),"feedback time")
    vs = versions(i)
    for v in vs:
        audit_source(i,v,full)
    require(load(folder(i)/"versions.json")=={v:sha(policy(i,v)) for v in vs},"validation pool")
    require(record(i+"-round1")<record(i+"-versions")<record(i+"-valid-draw"),"validation")
    require(all(record(i+"-train-"+v)<record(i+"-versions") and
                record(i+"-valid-"+v)<record(i+"-selection") for v in vs),"selection")
    require(record(i+"-selection")<record("freeze")<record(i+"-blind-draw"),"no early blind")
    require(record("freeze")<record(i+"-offline-draw"),"no early offline")
    total = 0
    for g in ("train","valid","blind"):
        names = list(dict.fromkeys(select(i)["mapping"].values())) if g=="blind" else vs
        require(sorted(names)==sorted(p.stem for p in (folder(i)/"results"/g).glob("*.json")),"results")
        for v in names:
            data = load(path(i,g,v))
            require(record(i+"-"+g+"-draw")<data["time"]<=record(i+"-"+g+"-"+v),"draw time")
            require(data["policy"]==sha(policy(i,v)),"selection bytes")
            for spec,r in zip(cases(i,g),data["rows"],strict=True):
                audit_game(v,spec,r)
                total += 1
        if full:
            evaluate(i,g,names,True)
    print("verified",i,total,select(i)["best"],flush=True)
    return total


def verify(full):
    for p in sorted((ROOT/"receipts").glob("*.json")):
        record(p.stem)
    for tag in ["design","freeze","summary"]+[i+"-"+k for i in REPS for k in ("post","delivery")]:
        record(tag)
    register()
    freeze()
    _,used = used_cases()
    require(len(used)==sum(sum(sizes) for sizes in SPLITS.values())*len(REPS),"sample")
    total = sum(audit(i,full) for i in REPS)
    report()
    from delivery import release,inspect_batch,package,archived
    for i in REPS:
        if full:
            release(i,False)
        for a,dest in load(folder(i)/"delivery.json").items():
            if dest["delivered"]:
                v = dest["version"]
                require(sha(package(i,a)/"scripts/policy.py")==sha(policy(i,v)),"export identity")
                for m in MODES:
                    p = archived(i,a,m)
                    require(load(p/"evidence.json")["records"]==inspect_batch(i,v,p,m,False),"offline")
    from calls import inspect_calls
    for label in ("explicit","natural"):
        inspect_calls(label)
    sys.path.insert(0,str(ROOT))
    from inspect_evidence import derive
    derive()
    from viewer import render
    render(False)
    print("T39",total,"episodes",len(used),"distinct evaluation devices",flush=True)


if __name__=="__main__":
    verify("--full" in sys.argv)
