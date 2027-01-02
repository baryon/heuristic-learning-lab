"""Host-only outcome labels. Counterfactual records never enter a picker packet."""
from pathlib import Path
from copy import deepcopy
import base64
import time
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import (module,task,runtime,play,check_run,KEYS,failures,BANK,dump_new,load_gz,read)


def feasible(k,p):
    mod=module(k)
    count=0
    def visit(g,t):
        nonlocal count
        count+=1
        if g.status!="playing":
            return [] if g.status=="won" else None
        assert t<mod.info["limit"]
        for u in range(mod.ACTIONS):
            child=deepcopy(g)
            child.step(u)
            result=visit(child,t+1)
            if result is not None:
                return [u]+result
        return None
    path=visit(mod.Game(p.copy()),0)
    return path,count


def execute(k,base,edits,driver=None):
    """Replay one scene from reset. edits maps time indices to forced actions."""
    mod=module(k)
    g=mod.Game(base["p"].copy())
    tape,actual,delays=[],[],[]
    start=time.perf_counter_ns()
    w=driver or runtime.Worker(task(k)/"baseline.py",len(g.image()))
    try:
        if driver is None:
            assert w.receive()==b"seccomp"
        for t in range(mod.info["limit"]):
            rgb=g.image()
            mark=time.perf_counter_ns()
            a,why=w.decide(rgb)
            delays.append((time.perf_counter_ns()-mark)//1000)
            tape.append([base64.b64encode(rgb).decode(),a,why])
            if t<=min(edits,default=mod.info["limit"]):
                assert tape[-1]==base["tape"][t]
            u=edits.get(t,a)
            if t in edits:
                assert a!=u
            actual.append(u)
            g.step(u)
            if g.status!="playing":
                break
        assert g.status in ("won","lost") and max(edits,default=-1)<len(tape)
        return dict(tape=tape,actual=actual,status=g.status,score=g.score,step_us=delays,
                    wall_us=(time.perf_counter_ns()-start)//1000)
    finally:
        if driver is None:
            w.close()


def behavior(v):
    return {key:v[key] for key in ("tape","actual","status","score")}


def search_more(k,base,w):
    """Iterative deepening. Distance counts overrides of advice on the new state."""
    mod=module(k)
    path={}
    queries=[]
    def visit(g,t,left):
        if g.status!="playing":
            return g.status=="won"
        assert t<mod.info["limit"]
        queries[-1]+=1
        a,_=w.decide(g.image())
        for u in [a]+[v for v in range(mod.ACTIONS) if left and v!=a]:
            child=deepcopy(g)
            child.step(u)
            if u!=a:
                path[t]=u
            if visit(child,t+1,left-int(u!=a)):
                return True
            path.pop(t,None)
        return False
    for depth in range(2,mod.info["limit"]+1):
        queries.append(0)
        if visit(mod.Game(base["p"].copy()),0,depth):
            assert depth==len(path)
            return path,queries
    raise AssertionError("feasibility disagrees")


def label(k,r):
    base=r["main"]
    p=base["p"]
    witness,count=feasible(k,p)
    ref=play(k,p,"reference")
    mod=module(k)
    w=runtime.Worker(task(k)/"baseline.py",len(mod.Game(p.copy()).image()))
    branches=[]
    try:
        assert w.receive()==b"seccomp"
        for t,(_,a,_) in enumerate(base["tape"]):
            for u in range(mod.ACTIONS):
                if a!=u:
                    branches.append(dict(t=t,u=u,run=execute(k,base,{t:u},w)))
        choices=[[v["t"],v["u"]] for v in branches if v["run"]["status"]=="won"]
        edits=None
        queries=[]
        if choices:
            assert witness is not None
            edits=dict([choices[0]])
        elif witness is not None:
            edits,queries=search_more(k,base,w)
    finally:
        w.close()
    demo=execute(k,base,edits) if edits else None
    if demo:
        assert demo["status"]=="won"
    return dict(id=r["id"],params=p,reference=ref,solvable=witness is not None,feasible_path=witness,
                visits=count,branches=branches,winners=choices,queries=queries,
                minimum=len(edits) if edits else None,
                edits=[list(v) for v in edits.items()] if edits else [],demo=demo)


def labels(k):
    return [load_gz(HERE/f"truth/{r['id']}.json.gz") for r in failures(k)]


def verify(k,r,data,replay):
    base=r["main"]
    p=base["p"]
    assert p==data["params"] and r["id"]==data["id"]
    check_run(k,p,"reference",data["reference"],False)
    eligible=data["feasible_path"] is not None
    assert eligible==data["solvable"]
    if eligible:
        g=module(k).Game(p.copy())
        for u in data["feasible_path"]:
            g.step(u)
        assert g.status=="won"
    assert data["winners"]==[[b["t"],b["u"]] for b in data["branches"] if b["run"]["status"]=="won"]
    assert bool(data["winners"])==(data["minimum"]==1)
    if replay:
        other=label(k,r)
        for key in ("reference","demo"):
            if not other[key]:
                continue
            for value in (data,other):
                value[key].pop("step_us")
                value[key].pop("wall_us")
        for value in (data,other):
            for v in value["branches"]:
                v["run"]=behavior(v["run"])
        assert other==data,r["id"]


def main(create,replay):
    for k in KEYS:
        for r in failures(k):
            dest=HERE/f"truth/{r['id']}.json.gz"
            if create:
                dump_new(dest,label(k,r))
            verify(k,r,load_gz(dest),replay)
        rows=labels(k)
        print(k,len(rows),sum(v["solvable"] for v in rows),sum(v["minimum"]==1 for v in rows),
              sum(len(v["branches"]) for v in rows),"reference disagreements",
              sum((v["reference"]["row"]["status"]=="won")!=v["solvable"] for v in rows),flush=True)


if __name__=="__main__":
    main("--create" in sys.argv,"--replay" in sys.argv)
