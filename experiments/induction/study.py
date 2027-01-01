"""Slot dispatch, release of visible training records, two-stage version gate."""
from pathlib import Path
import difflib
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *


def roles(seed):
    rng = random.Random(seed)
    return {i:{a:f"{i}-{n}" for n,a in enumerate(rng.sample(list(ARMS),3))} for i in REPS}


def register():
    p = ROOT/"assignment.json"
    if not p.exists():
        seed = secrets.randbits(63)
        obj(p,dict(seed=seed,slots=roles(seed)))
    require(load(p)["slots"]==roles(load(p)["seed"]),"assignment")
    if not (ROOT/"history.json").exists():
        obj(ROOT/"history.json",secrets.SystemRandom().sample(J.population(),24))
    require(len(retired())==24 and retired()<=set(J.population()),"history")
    record("design",[ROOT/f for f in ("protocol.md","author.md","author","task","channel.py","test_task.py",
               "bench.py","study.py","metrics.py","developer.md","hand.py","assignment.json","history.json")]+[CORE,GEN])


def slot(work,i,a):
    return work/load(ROOT/"assignment.json")["slots"][i][a]


def packet(work,i,a):
    d = slot(work,i,a)
    d.mkdir(exist_ok=True,parents=True)
    for f in (ROOT/"history.json",ROOT/"developer.md",ROOT/"hand.py",TASK/"task.json",GEN/"SKILL.md"):
        keep(d/f.name,f.read_bytes())
    obj(d/"role.json",dict(role=a,access=dict(A="active",B="passive",C="random")[a]))
    return listing(d)


def begin(work):
    register()
    for i in REPS:
        draw(i,"train")
        obj(folder(i)/"packets.json",{a:packet(work,i,a) for a in ARMS})
        record(i+"-packets",[folder(i)/"packets.json"])


def feedback(i,a):
    data = []
    for r in rows(i,"train",a+"0"):
        # Include only this policy's commitments and readings visible to the end of its trial.
        data.append(dict(mode=r["variant"],visible=r["visible"],decisions=r["decisions"]))
    scores = stats(i,"train",a+"0")
    return dict(summary=scores,stop=all(scores[m]["exact"]==scores[m]["wins"]==scores[m]["n"]
                                      for m in MODES) and not scores["errors"],games=data)


def journal(i,v):
    return folder(i)/"journal"/(v+".json")


def receive(work,i,a,n):
    v = a+n
    d = slot(work,i,a)
    while not (d/("done"+n+".json")).exists():
        time.sleep(1)
    if journal(i,v).exists():
        record(i+"-"+v)
        return
    submitted = load(d/("done"+n+".json"))
    plan = load(d/("plan"+n+".json"))
    previous = load(journal(i,a+"0")) if n=="1" else {}
    initial = load(d/"start.json")["time"] if n=="0" else load(folder(i)/"returned.json")[a]["time"]
    require(initial<plan["time"]<submitted["time"],"sequence")
    require(plan["plan"]==sha(d/n/"plan.md") and submitted["files"]==listing(d/n),"changed after submission")
    for filename in submitted["files"]:
        keep(source(i,v)/filename,(d/n/filename).read_bytes())
    obj_ = meta(i,v)
    units = previous.get("units",0)+obj_["visits"]+obj_["sim_steps"]
    wall = previous.get("wall",0)+(submitted["time"]-initial)/1e9
    package = resources(i,v)
    obj(journal(i,v),dict(assigned=d.name,plan=plan,submitted=submitted,started=initial,
                           units=units,wall=wall,package=package,
                           qualified=units<=3000000 and wall<=1200 and bool(package["package"])))
    files = [source(i,v),journal(i,v)]
    if n=="1":
        diff = difflib.unified_diff(policy(i,a+"0").read_text().splitlines(),policy(i,v).read_text().splitlines(),
                                    fromfile=a+"0",tofile=v,n=0,lineterm="")
        patch = folder(i)/"changes"/(a+".patch")
        keep(patch,("\n".join(diff)+"\n").encode())
        files.append(patch)
    record(i+"-"+v,files)


def valid(i,g,v):
    s = stats(i,g,v)
    return (load(journal(i,v[:2]))["qualified"] and not s["errors"] and not s["missing"] and
            s["peak_kib"]<=131072 and s["maximum_us"]<=2000000 and s["all_us"][1]<=100000)


def rank(i,g,v):
    s = stats(i,g,v)["stress"]
    return tuple(s[x] for x in ("exact","unseen","wins","points"))


def versions(i):
    return [a+"0" for a in ARMS]+[a+"1" for a in ARMS if not feedback(i,a)["stop"]]


def choice(i,a):
    parent = a+"0"
    v = a+"1"
    groups = ("train","valid")
    safe = lambda x: all(valid(i,g,x) for g in groups)
    if v in versions(i) and safe(v):
        if not safe(parent) or all(rank(i,g,v)>rank(i,g,parent) and
           stats(i,g,v)["standard"]["wins"]>=stats(i,g,parent)["standard"]["wins"]-1 for g in groups):
            return v
    return parent if safe(parent) else None


def select(i):
    best = {a:choice(i,a) for a in ARMS}
    names = list(dict.fromkeys([a+"0" for a in ARMS]+[v for v in best.values() if v]))
    if best["A"]:
        names.extend([best["A"]+c for c in "BC"])
    seen = {}
    mapping = {}
    for v in names:
        key = (sha(policy(i,v)),v[0],v[2:])
        mapping[v] = seen.setdefault(key,v)
    return dict(best=best,mapping=mapping,hashes={v:sha(policy(i,v)) for v in names})


def round_(work,i,n):
    record("design")
    vs = [a+n for a in ARMS if n=="0" or not feedback(i,a)["stop"]]
    for v in vs:
        receive(work,i,v[0],n)
    record(i+"-round"+n,[journal(i,v) for v in vs] or [folder(i)/"returned.json"])
    evaluate(i,"train",vs)
    if n=="0":
        returned = {}
        for a in ARMS:
            f = slot(work,i,a)/"feedback.json"
            obj(f,feedback(i,a))
            returned[a] = dict(time=f.stat().st_mtime_ns,sha=sha(f))
        obj(folder(i)/"returned.json",returned)
        record(i+"-returned",[folder(i)/"returned.json"])


def validate(i):
    vs = versions(i)
    record(i+"-round1")
    obj(folder(i)/"versions.json",{v:sha(policy(i,v)) for v in vs})
    record(i+"-versions",[folder(i)/"versions.json"])
    evaluate(i,"valid",vs)
    obj(folder(i)/"selection.json",select(i))
    record(i+"-selection",[folder(i)/"selection.json"])
    print(i,select(i)["best"])


def freeze():
    for i in REPS:
        record(i+"-selection")
        require(load(folder(i)/"selection.json")==select(i),"selection")
    obj(ROOT/"freeze.json",{i:select(i) for i in REPS})
    record("freeze",[ROOT/"freeze.json",ROOT/"review.md"])


if __name__=="__main__":
    command,*args = sys.argv[1:]
    if command=="begin":
        begin(Path(args[0]))
    elif command=="round":
        round_(Path(args[0]),args[1],args[2])
    elif command=="valid":
        validate(args[0])
    elif command=="freeze":
        freeze()
    elif command=="blind":
        record("freeze")
        for i in REPS:
            s = select(i)
            require(s==load(ROOT/"freeze.json")[i],"different selection")
            evaluate(i,"blind",list(dict.fromkeys(s["mapping"].values())))
            draw(i,"offline")
