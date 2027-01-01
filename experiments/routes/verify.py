"""Recompute the frozen decision tree. --full also replays the actual restricted workers."""
import argparse
import ast
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *
from delivery import baseline,release,inspect_batch
from diagnose import diagnostics
from beads import audit_beads


def encoded(item):
    blob = (json.dumps(item,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    return hashlib.sha256(blob).hexdigest()


def source_audit(i,v):
    a,n = v[0],int(v[1])
    h = load(handin(i,v))
    directory = folder(i,v)
    m = meta(i,v)
    check(h["submission"]["hashes"]==hashes(directory) and h["digest"]==digest(src(i,v)),v)
    check(h["plan"]["plan"]==digest(directory/"plan.md"),"plan")
    check(h["start"]<=h["plan"]["time"]<=h["submission"]["time"]<=receipt(i+"-"+v),"submission time")
    check(h["slot"]==load(ROOT/"allocation.json")["slots"][i][a+("+" if n else "")],"slot")
    check(h["plan"]["parent"]==m["parent"]==(past(i,a,n-1)["parent"] if n else None),"wrong parent")
    old = load(handin(i,a+str(n-1))) if n>1 else {}
    initial_cost = load(handin(i,initial(a))) if n else {}
    steps = old.get("steps",initial_cost.get("steps",0))+m["sim_steps"]
    seconds = old.get("stage_s",0)+(h["submission"]["time"]-h["start"])/1e9
    check(seconds==h["stage_s"] and steps==h["steps"],"accounting")
    if n:
        prev = load(root(i)/f"return{n-1}.json")[a]["time"]
        check(prev<=h["start"],"feedback timestamp")
    ok = (steps<=3000000 and seconds<=(1500 if n else 1200) and weights(i,v)["parameters"]<=8192
          and package_size(i,v)<=512*1024)
    check(h["compliant"]==ok and h["weights"]==weights(i,v),"resource gate")
    if a=="C":
        check(m["route"]=="code","fixed code")
    if m["route"]=="code":
        check(h["weights"]==dict(parameters=0,bytes=0),"code route")
    else:
        check(m["route"] in ("model","hybrid") and (directory/"ablate.py").is_file(),"learned route")
        tree = ast.parse(src(i,v).read_text())
        literal, = [ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign)
                    and isinstance(x.targets[0],ast.Name) and x.targets[0].id=="WEIGHTS"]
        check(json.loads(json.dumps(literal))==load(directory/"weights.json"),"weight values")


def retrain(i,v):
    if meta(i,v)["route"]=="code":
        return
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        work = base/v[1]
        work.mkdir()
        for p in ("demo.json","task.json","baseline.py"):
            if (taskdir(i)/p).exists():
                shutil.copyfile(taskdir(i)/p,base/p)
        for k in hashes(folder(i,v)):
            if k not in ("weights.json","curve.json"):
                out = work/k
                out.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(folder(i,v)/k,out)
        subprocess.run([sys.executable,"-B","train.py"],cwd=work,check=True,timeout=1500,stdout=subprocess.PIPE)
        for p in ("weights.json","curve.json"):
            check(load(work/p)==load(folder(i,v)/p),(i,v,"training replay",p))


def audit(i,full=False):
    check(receipt("design")<receipt(i+"-train-draw")<receipt(i+"-train-base")<receipt(i+"-first"),"first")
    check(receipt(i+"-first")<min(receipt(i+"-A0"),receipt(i+"-C0")),"first author")
    copytime = receipt(i+"-copies")
    check(max(receipt(i+"-A0"),receipt(i+"-C0"))<copytime<receipt(i+"-round0"),"inheritance")
    with tempfile.TemporaryDirectory() as tmp:
        for roles,later,label in (("AC",False,"first"),(ARMS,True,"copies")):
            packets = {a:package(i,a,Path(tmp),later) for a in roles}
            check(packets==load(root(i)/(label+".json")),label)
            if later:
                check(packets["A"]==packets["R"],"unequal shared inputs")
    for n in range(4):
        arms = active(i,n)
        if not arms:
            break
        end = receipt(i+"-return"+str(n))
        gate_time = receipt(i+"-round"+str(n))
        if n:
            check(receipt(i+"-return"+str(n-1))<gate_time<receipt(i+f"-check{n}-draw")<end,"confirmation")
        returned = load(root(i)/f"return{n}.json")
        for a in arms:
            v = a+str(n)
            source_audit(i,v)
            if full:
                retrain(i,v)
            check(receipt(i+"-"+v)<=gate_time,"source time")
            record_time = load(result_path(i,"train",v))["time"]
            if all(digest(src(i,other))!=digest(src(i,v)) for other in phases(i)["train"][:phases(i)["train"].index(v)]):
                check(gate_time<=record_time<=end,"evaluation order")
        for a in (arms if n else ARMS):
            check(decision(i,a,n)==past(i,a,n),(i,a,n))
            check(encoded(feedback_at(i,a,n))==returned[a]["digest"],"feedback content")
    check(load(root(i)/"shortlist.json")==shortlist(i),"validation candidates")
    check(load(root(i)/"selection.json")==selection(i)==load(ROOT/"freeze.json")[i],"selected")
    check(end<receipt(i+"-short")<receipt(i+"-valid-draw")<receipt(i+"-selection")<receipt("freeze")
          <min(receipt(i+"-blind-draw"),receipt(i+"-offline-draw")),"late draws")
    for g,versions in phases(i).items():
        for v in by_hash(i,versions):
            p = result_path(i,g,v)
            when = load(p)["time"]
            check(receipt(i+"-"+g+"-draw")<when,"batch start")
            if g.startswith("check"):
                check(when<receipt(i+"-return"+g[-1]),"unexpected confirmation")
            if g=="valid":
                check(when<receipt(i+"-selection"),"late validation")
            for (m,s,c),r in zip(pairs(i,g),records(i,g,v),strict=True):
                check(m==r["variant"] and len(r["us"])==r["steps"],"mode")
                if r["status"] not in ("won","lost"):
                    check(r["score"]==0,"retained failures")
        if full:
            evaluate(i,g,versions,True)
    if full:
        diagnostics(i)
        if i.startswith("I"):
            audit_beads(i)
        baseline(i,False)
        release(i,False)
    print(i,"OK",flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full",action="store_true")
    args = p.parse_args()
    register()
    for r in (ROOT/"receipts").glob("*.json"):
        receipt(r.stem)
    for t in "SIP":
        check_splits(t)
    if args.full:
        subprocess.run([sys.executable,"-ISB",ROOT/"calibrate.py"],check=True)
        subprocess.run([sys.executable,"-ISB",ROOT/"test_routes.py"],check=True)
    for i in IDS:
        audit(i,args.full)
    data = result()
    check(load(ROOT/"summary.json")==data and not data["errors"],"summary")
    from tables import publish
    from calls import inspect_calls
    for label in ("explicit","natural"):
        inspect_calls(label)
    publish()
    if args.full:
        from viewer import render
        render()
    print("T38",data["episodes"],data["totals"],data["aggregate"]["A-C"]["stress"])


if __name__=="__main__":
    main()
