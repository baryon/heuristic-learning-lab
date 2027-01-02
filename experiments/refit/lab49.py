"""Host-only T49 evaluation. No field observations cross identities."""
import base64
from copy import deepcopy
import gzip
import importlib.util
import json
from pathlib import Path
import random
import secrets
import subprocess
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from desk import read,encode,persist,digest

ROOT=HERE.parents[1]
SKILLS=ROOT/".agents/skills"
spec=importlib.util.spec_from_file_location("rgb49",SKILLS/"learn-observable-task/scripts/run.py")
runtime=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)
KEYS="FGR"


def git(*args):
    return subprocess.check_output(["git","-C",HERE,*args],text=True).strip()


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    b=encode(data).encode()
    with path.open("xb") as f:
        f.write(gzip.compress(b,mtime=0) if path.suffix==".gz" else b)


def load(path):
    if path.suffix==".gz":
        return json.loads(gzip.decompress(path.read_bytes()))
    return read(path)


def task(k):
    return HERE/"tasks"/k


def module(k):
    return runtime.load_task(task(k))


def v0(k):
    return task(k)/"baseline.py"


def policy(k,n):
    return v0(k) if n=="V0" else HERE/"developers"/n/"policy.py"


def game(m,p,changed):
    return m.Game(list(map(int,p)),changed)


def execute(m,k,p,changed,path):
    shim=SimpleNamespace(info=m.info,make=lambda i,v:game(m,p,changed))
    trace=[]
    start=time.perf_counter_ns()
    row,delays=runtime.episode(shim,path,0,trace=trace)
    return dict(row=row,tape=trace,step_us=delays,wall_us=(time.perf_counter_ns()-start)//1000)


def deterministic(run):
    return [run["row"],run["tape"]]


def observe(k,p,changed,source=None,t=None,u=None):
    m=module(k)
    g=game(m,p,changed)
    start=time.perf_counter_ns()
    w=runtime.Worker(v0(k),len(g.image()))
    steps=[]
    delays=[]
    try:
        mode=w.receive().decode()
        assert mode=="seccomp"
        for i in range(m.info["limit"]):
            rgb=g.image()
            tick=time.perf_counter_ns()
            a,why=w.decide(rgb)
            delays.append((time.perf_counter_ns()-tick)//1000)
            assert type(a) is int and a in range(m.ACTIONS)
            if source is not None and i<=t:
                assert source["steps"][i]==[list(rgb),a,a,why]
            action=u if t==i else a
            steps.append([list(rgb),a,action,why])
            g.step(action)
            if g.status!="playing":
                break
        assert g.status in ("won","lost") and (source is None or len(steps)>t)
        outcome=dict(p=p,steps=steps,status=g.status,score=g.score,end=list(g.image()))
    finally:
        w.close()
    return outcome,dict(mode=mode,step_us=delays,wall_us=(time.perf_counter_ns()-start)//1000)


def discrepancy(m,r):
    # Same actions in the documented contract. At terminal, observe score and RGB too.
    g=game(m,r["p"],False)
    for t,(rgb,_,action,_) in enumerate(r["steps"]):
        if g.status!="playing" or list(g.image())!=rgb:
            return t
        g.step(action)
    if g.status!=r["status"] or g.score!=r["score"] or list(g.image())!=r["end"]:
        return len(r["steps"])
    return None


def solve(m,p,changed):
    # A path certifies possibility under full knowledge of this one contract.
    # No path after exhausting the legal tree certifies impossibility.
    nodes=0
    def visit(g,depth):
        nonlocal nodes
        nodes+=1
        if g.status!="playing":
            return [] if g.status=="won" else None
        assert depth<m.info["limit"]
        for a in range(m.ACTIONS):
            child=deepcopy(g)
            child.step(a)
            result=visit(child,depth+1)
            if result is not None:
                return [a]+result
        return None
    path=visit(game(m,p,changed),0)
    return dict(actions=path,nodes=nodes)


def reserved(m):
    seen=set()
    for seed in range(4000):
        r=random.Random(seed)
        p="".join(str(r.randrange(10)) for _ in range(8))
        for changed,variant in enumerate(["standard","stress"]):
            g=m.make(seed,variant)
            assert g.case_id==p and g.image()==game(m,p,bool(changed)).image()
        seen.add(p)
    return seen


def draw(m,rng,count,seen):
    points=[]
    images={game(m,p,False).image() for p in seen}
    while len(points)<count:
        p="".join(str(rng.randrange(10)) for _ in range(8))
        rgb=game(m,p,False).image()
        assert rgb==game(m,p,True).image()
        if p not in seen and rgb not in images:
            points.append(p)
            seen.add(p)
            images.add(rgb)
    return points


def check_task(k,create=False,replay=False):
    m=module(k)
    assert m.ACTIONS in (2,3) and 5<=m.info["limit"]<=8
    points=draw(m,random.Random(49000+ord(k)),12,reserved(m))
    path=HERE/f"checks/{k}.json.gz"
    data=[] if create else load(path)
    counts=[]
    for changed in (False,True):
        wins=possible=0
        for i,p in enumerate(points):
            g=game(m,p,changed)
            assert g.case_id==p and g.status=="playing"
            frame=g.image()
            assert len(frame)==3*m.info["width"]*m.info["height"]<=72
            for bad in (-1,m.ACTIONS,None,True,0.5):
                try:
                    g.step(bad)
                except ValueError:
                    assert frame==g.image()
                else:
                    raise AssertionError((k,bad))
            if create:
                data.append(dict(p=p,changed=changed,run=execute(m,k,p,changed,v0(k)),truth=solve(m,p,changed)))
            v=data[12*int(changed)+i]
            assert v["p"]==p and v["changed"]==changed
            if replay:
                assert deterministic(v["run"])==deterministic(execute(m,k,p,changed,v0(k)))
                assert v["truth"]==solve(m,p,changed)
            for enc,u,why in v["run"]["tape"]:
                assert g.image()==base64.b64decode(enc)
                g.step(u)
            assert v["run"]["row"]["mode"]=="seccomp" and g.status==v["run"]["row"]["status"]
            assert g.status in ("won","lost")
            wins+=g.status=="won"
            possible+=v["truth"]["actions"] is not None
        counts.append((wins,possible))
    if create:
        save(path,data)
    print(k,"pilot (wins,feasible)",counts)


def inputs():
    paths=[HERE/f for f in ("protocol.md","freeze.md","author.md","desk.py","developer.md","access.md",
                            "field.py","edit.py","station.py","lab49.py","evaluate.py")]
    paths.extend(task(k)/f for k in KEYS for f in ("rules.md","baseline.py","judge.py","task.json","notes.md"))
    paths.extend(SKILLS/f for f in ("develop-executable-skill/SKILL.md","develop-executable-skill/scripts/release.py",
                                    "learn-observable-task/scripts/run.py","learn-observable-task/scripts/worker.py",
                                    "build-adaptive-rgb/scripts/bundle.py"))
    return {str(p.relative_to(ROOT)):runtime.sha(p) for p in paths}


def setup():
    for k in KEYS:
        if not (HERE/f"checks/{k}.json.gz").exists():
            check_task(k,create=True)
        else:
            check_task(k,replay=True)
    arms={}
    for k in KEYS:
        b=secrets.randbits(1)
        for i in (0,1):
            arms[k+str(i)]="BC"[i^b]
    save(HERE/"inputs.json",inputs())
    save(HERE/"assignment.json",dict(arms=arms,change={k:1+secrets.randbits(1) for k in KEYS}))


if __name__=="__main__":
    if "--setup" in sys.argv:
        setup()
    else:
        for k in KEYS:
            check_task(k,replay="--replay" in sys.argv)
