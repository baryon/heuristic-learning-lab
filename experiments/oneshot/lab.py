"""Shared RGB runner and immutable T48 records."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import base64
import json
import random
import secrets
import sys
import time

HERE=Path(__file__).resolve().parent
SKILL=HERE.parents[1]/".agents/skills"
sys.path[:0]=[str(HERE),str(SKILL/"learn-observable-task/scripts")]
import importlib.util
spec=importlib.util.spec_from_file_location("rgb_runtime",SKILL/"learn-observable-task/scripts/run.py")
runtime=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)
from desk import save,digest,persist,encode,read,signature

import gzip
from desk import DIRECTION,archive
KEYS="PQW"
BANK=HERE/"bank"


def dump_new(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:
        raw=encode(obj).encode()
        f.write(gzip.compress(raw,mtime=0) if path.suffix==".gz" else raw)


def load_gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def dossier(folder,n):
    data=load_gz(HERE/folder/(n+".json.gz"))
    return {s:json.loads(v) if s.endswith(".json") else v for s,v in data.items()}


def require(test,message):
    if not test:
        raise ValueError(message)


def task(k):
    return HERE/"tasks"/k


def module(k):
    return runtime.load_task(task(k))


def play(k,p,driver="baseline"):
    mod=module(k)
    shim=SimpleNamespace(info=mod.info,make=lambda i,v:mod.Game(p.copy()))
    tape=[]
    start=time.perf_counter_ns()
    row,us=runtime.episode(shim,task(k)/(driver+".py"),0,trace=tape)
    return dict(p=p,row=row,tape=tape,step_us=us,wall_us=(time.perf_counter_ns()-start)//1000)


def check_run(k,p,driver,item,replay):
    assert item["p"]==p
    assert item["row"]["mode"]=="seccomp"
    assert len(item["tape"])==len(item["step_us"])==item["row"]["steps"]
    if replay:
        new=play(k,p,driver)
        assert new["tape"]==item["tape"] and new["row"]==item["row"]


def visible(item):
    return dict(p=item["p"],steps=[[list(base64.b64decode(im)),u,why] for im,u,why in item["tape"]])


def package(k,failed,neighbors):
    win=next((r for r in neighbors if r["row"]["status"]=="won"),None)
    return dict(failed=visible(failed),control=visible(win) if win else None,n=module(k).ACTIONS)


def scenes(k,rng,count,seen):
    generated=[]
    while len(generated)<count:
        p=[rng.randrange(10) for _ in range(10)]
        if tuple(p) not in seen:
            generated.append(p)
            seen.add(tuple(p))
    return generated


def variants(p,rng,seen):
    changes=[(i,x) for i,y in enumerate(p) for x in range(10) if x!=y]
    rng.shuffle(changes)
    for i,x in changes:
        q=p.copy()
        q[i]=x
        if tuple(q) not in seen:
            seen.add(tuple(q))
            yield q


def neighbor_runs(k,p,rng,seen,stored=None,replay=False):
    selected=[]
    for q in variants(p,rng,seen):
        if stored is None:
            item=play(k,q)
        else:
            item=stored[len(selected)]
            check_run(k,q,"baseline",item,replay)
        selected.append(item)
        if item["row"]["status"]=="won" or len(selected)==6:
            break
    if stored is not None:
        assert stored==selected
    return selected


def inputs():
    files={}
    for k in KEYS:
        for f in ("task.json","judge.py","reference.py","baseline.py","rules.md"):
            files[f"tasks/{k}/{f}"]=runtime.sha(task(k)/f)
    for f in ("protocol.md","freeze.md","author.md","picker.md","cue.md","desk.py","lab.py","select48.py","oracle.py","execute.py"):
        files[f]=runtime.sha(HERE/f)
    for f in ("develop-executable-skill/SKILL.md","develop-executable-skill/scripts/release.py",
              "learn-observable-task/scripts/run.py","learn-observable-task/scripts/worker.py"):
        files[f".agents/skills/{f}"]=runtime.sha(SKILL/f)
    return files


def setup():
    dump_new(HERE/"inputs.json",inputs())
    for k in KEYS:
        rng=random.Random(480100+ord(k))
        seen=set()
        cases=[play(k,p) for p in scenes(k,rng,16,seen)]
        counts=Counter(c["row"]["status"] for c in cases)
        print(k,counts)
        idx=next((i for i,c in enumerate(cases) if c["row"]["status"]=="lost"),None)
        adj=neighbor_runs(k,cases[idx]["p"],rng,seen) if idx is not None else []
        dump_new(HERE/f"examples/{k}.json.gz",dict(cases=cases,index=idx,adj=adj))
        assert counts["won"] and counts["lost"] and sum(counts.values())==counts["won"]+counts["lost"]
    arms={}
    for k in KEYS:
        bit=secrets.randbits(1)
        for i in range(2):
            arms[k+str(i)]="BC"[bit^i]
    dump_new(HERE/"arms.json",arms)


def packet(n):
    k=n[0]
    d=load_gz(HERE/f"examples/{k}.json.gz")
    brief=(HERE/"picker.md").read_text()
    if read(HERE/"arms.json")[n]=="C":
        brief+="\n"+(HERE/"cue.md").read_text()
    return {"brief":brief,"rules.md":(task(k)/"rules.md").read_text(),
            "baseline.py":(task(k)/"baseline.py").read_text(),
            "example.json":encode(package(k,d["cases"][d["index"]],d["adj"]))}


def stream(key,k,stage):
    return random.Random(int(digest([key,k,stage]),16))


def scene_bank(k,create=False,replay=False):
    key=read(BANK/"draw.json")["seed"]
    example=load_gz(HERE/f"examples/{k}.json.gz")
    seen={tuple(c["p"]) for c in example["cases"]+example["adj"]}
    path=BANK/(k+".json.gz")
    cases=[] if create else load_gz(path)
    rng=stream(key,k,"controls")
    fallback=stream(key,k,"fallback")
    mod=module(k)
    points=scenes(k,stream(key,k,"uniform"),48,seen)
    for i,p in enumerate(points):
        if create:
            row=dict(id=f"{k}{i:02d}",main=play(k,p))
            cases.append(row)
        else:
            row=cases[i]
            assert row["id"]==f"{k}{i:02d}"
            check_run(k,p,"baseline",row["main"],replay)
        assert row["main"]["row"]["status"] in ("lost","won")
        if row["main"]["row"]["status"]=="lost":
            adj=neighbor_runs(k,p,rng,seen,None if create else row["neighbors"],replay)
            fb=fallback.choice([[t,u] for t,(_,a,_) in enumerate(row["main"]["tape"])
                                for u in range(mod.ACTIONS) if u!=a])
            if create:
                row.update(neighbors=adj,fallback=fb)
            else:
                assert fb==row["fallback"]
    mod=module(k)
    assert len(cases)==48 and len({mod.Game(list(p)).image() for p in seen})==len(seen)
    if create:
        dump_new(path,cases)
    return cases


def failures(k):
    return [r for r in load_gz(BANK/f"{k}.json.gz") if r["main"]["row"]["status"]=="lost"]


def draw():
    import subprocess
    def git(*args):
        return subprocess.check_output(["git","-C",HERE,*args],text=True).strip()
    assert not git("status","--porcelain","--",".")
    assert read(HERE/"inputs.json")==inputs()
    dump_new(BANK/"draw.json",dict(seed=secrets.randbits(63),commit=git("rev-parse","HEAD"),time=time.time()))
    for k in KEYS:
        table=scene_bank(k,create=True)
        print(k,len(failures(k)),"failures",sum(len(r.get("neighbors",[])) for r in table),"neighbors")


def collect(pool):
    for n in read(HERE/"arms.json"):
        captured=archive(pool,n,HERE/"pickers")
        for name in ("pick.py","notes.md"):
            path=HERE/"pickers"/n/name
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("x") as f:
                f.write("\n".join(s.rstrip() for s in captured[name].rstrip().splitlines())+"\n")


if __name__=="__main__":
    op=sys.argv[1]
    if op=="setup":
        setup()
    if op=="draw":
        draw()
    if op=="launch":
        for n in read(HERE/"arms.json"):
            save(Path(sys.argv[2]),n,"picker",packet(n))
    if op=="collect":
        collect(Path(sys.argv[2]))
