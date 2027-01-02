"""Freezing, paired validation and independent post-selection test. No write on replay."""
from collections import Counter
import json
from pathlib import Path
import random
import secrets
import sys
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab49 as lab
from lab49 import KEYS,read,load,save,digest,policy,runtime


def names(k):
    return ["V0",k+"0",k+"1"]


def journal(n):
    d=load(HERE/f"developers/{n}.json.gz")
    return json.loads(d[max(f for f in d if f.startswith("call-"))])["journal"]


def versions():
    return {n:dict(sha256=runtime.sha(policy(n[0],n)),route=read(policy(n[0],n).with_name("route.json")))
            for n in read(HERE/"assignment.json")["arms"]}


def lock(path):
    assert not lab.git("status","--porcelain","--","inputs.json","developers","assignment.json","tasks")
    assert lab.inputs()==read(HERE/"inputs.json")
    save(path,dict(commit=lab.git("rev-parse","HEAD"),time=time.time(),versions=versions()))


def points(k,split):
    m=lab.module(k)
    seen=lab.reserved(m)
    seen.update(r["p"] for r in load(HERE/f"checks/{k}.json.gz"))
    for n in names(k)[1:]:
        seen.update(r["p"] for r in journal(n)["runs"])
    if split=="test":
        seen.update(points(k,"validation"))
    seed=read(HERE/split/"draw.json")["seed"]
    return lab.draw(m,random.Random(int(digest([k,seed,split]),16)),24 if split=="validation" else 64,seen)


def check(m,k,p,changed,n,item,replay):
    row=item["row"]
    assert row["case"]==p and row["seed"]==0  # explicit p in the shim, not a generator call
    if row["status"] in ("won","lost"):
        import base64
        import hashlib
        g=lab.game(m,p,changed)
        h=hashlib.sha256()
        for enc,u,why in item["tape"]:
            rgb=base64.b64decode(enc)
            assert g.image()==rgb
            h.update(rgb+json.dumps([u,why],sort_keys=True,ensure_ascii=True).encode()+b"\n")
            g.step(u)
        assert g.status==row["status"] and g.score==row["score"] and row["trace"]==h.hexdigest()
        assert row["mode"]=="seccomp" and row["steps"]==len(item["tape"])==len(item["step_us"])
    if replay:
        fresh=lab.execute(m,k,p,changed,policy(k,n))
        assert lab.deterministic(fresh)==lab.deterministic(item),(p,n,changed)


def trial(m,k,p,changed):
    runs={n:lab.execute(m,k,p,changed,policy(k,n)) for n in names(k)}
    return dict(p=p,changed=changed,truth=lab.solve(m,p,changed),runs=runs)


def table(k,split,create=False,replay=False):
    m=lab.module(k)
    path=HERE/split/(k+".json.gz")
    rows=[] if create else load(path)
    ps=points(k,split)
    for i,p in enumerate(ps):
        for j in (0,1):
            changed=bool(j)
            if create:
                rows.append(trial(m,k,p,changed))
            v=rows[2*i+j]
            assert v["p"]==p and v["changed"] is changed and set(v["runs"])==set(names(k))
            for n,r in v["runs"].items():
                check(m,k,p,changed,n,r,replay)
                if r["row"]["status"]=="won":
                    assert v["truth"]["actions"] is not None
            path_found=v["truth"]["actions"]
            if path_found is not None:
                g=lab.game(m,p,changed)
                for u in path_found:
                    g.step(u)
                assert g.status=="won"
            if replay:
                assert lab.solve(m,p,changed)==v["truth"]
    assert len(rows)==2*len(ps)
    if create:
        save(path,rows)
    print(split,k,len(rows),[sum(x["runs"][n]["row"]["status"]=="won" for x in rows) for n in names(k)],flush=True)
    return rows


def count(rows,n):
    cells=Counter()
    errors=[]
    for r in rows:
        before=r["runs"]["V0"]["row"]["status"]
        after=r["runs"][n]["row"]["status"]
        assert before in ("won","lost")
        if after not in ("won","lost"):
            errors.append(r["p"])
        cells[before=="won",after=="won"]+=1
    new=cells[False,True]
    lost=cells[True,False]
    return dict(n=len(rows),possible=sum(x["truth"]["actions"] is not None for x in rows),
                base=cells[True,True]+lost,won=cells[True,True]+new,both=cells[True,True],
                neither=cells[False,False],gain=new,loss=lost,net=new-lost,errors=errors)


def choice(k,rows,n):
    old=count([r for r in rows if not r["changed"]],n)
    change=count([r for r in rows if r["changed"]],n)
    take=change["net"]>0 and old["loss"]==0 and not (old["errors"] or change["errors"])
    chosen=n if take else "V0"
    route=read(policy(k,n).with_name("route.json")) if take else {"route":"code"}
    return dict(old=old,change=change,selected=chosen,sha256=runtime.sha(policy(k,chosen)),route=route)


def evaluate(split,create=False,replay=False):
    assert lab.inputs()==read(HERE/"inputs.json")
    sealed=read(HERE/"sealed.json")
    assert sealed["versions"]==versions()
    draw=HERE/split/"draw.json"
    prev=HERE/("selected.json" if split=="test" else "sealed.json")
    if create:
        assert not lab.git("status","--porcelain","--","developers","tasks",prev.name)
        lab.git("ls-files","--error-unmatch",prev.name)
        save(draw,dict(seed=secrets.randbits(63),commit=lab.git("rev-parse","HEAD"),
                       lock=digest(read(prev)),time=time.time()))
    assert read(draw)["lock"]==digest(read(prev)) and read(draw)["time"]>=read(prev)["time"]
    selected={}
    for k in KEYS:
        rows=table(k,split,create,replay)
        if split=="validation":
            selected.update({n:choice(k,rows,n) for n in names(k)[1:]})
    if split=="validation":
        dest=HERE/"selected.json"
        if create:
            save(dest,dict(time=time.time(),choices=selected))
        assert read(dest)["choices"]==selected
        print("selection",{n:s["selected"] for n,s in selected.items()})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if "--seal" in sys.argv:
        lock(HERE/"sealed.json")
    else:
        for split in ("validation","test"):
            if split in sys.argv or not ({"test","validation"} & set(sys.argv)):
                evaluate(split,"--create" in sys.argv,"--replay" in sys.argv)
