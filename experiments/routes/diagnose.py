"""Diagnostics performed only after blind decisions. Original action scores never change."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def planning(cases):
    images = []
    judge = task("P")
    for m,s,_ in cases:
        frame = judge.make(s,m).image()
        images.append("".join(str(int(frame[j:j+3] in (b"\xff\xb4\x3c",b"\x46\xd6\xd0")))
                              for j in range(0,240,3)))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"bounds"
        subprocess.run(["c++","-O3","-std=c++17",ROOT/"bounds.cpp","-o",exe],check=True)
        lines = subprocess.check_output([exe],input="\n".join(images)+"\n",text=True)
    for line in lines.splitlines():
        score,path,count = line.split()
        yield dict(score=int(score),actions=list(map(int,path)),states=int(count))


@lru_cache(None)
def moves(cool):
    targets = []
    for a in range(5):
        if a and cool[a-1]:
            continue
        new = tuple(a if a==j+1 else max(0,c-1) for j,c in enumerate(cool))
        targets.append((a,new))
    return targets


def sky(events):
    # At equal cooldowns and time, higher cumulative score dominates.
    frontier = {(0,0,0,0):(0,0)}
    for values in events:
        nxt = {}
        for state,(score,key) in frontier.items():
            for a,target in moves(state):
                n = score+(values[a-1] if a else 0)
                if target not in nxt or nxt[target][0]<n:
                    nxt[target] = (n,key*5+a)
        frontier = nxt
    maximum,k = max(frontier.values())
    return dict(score=maximum,actions=[(k//(5**t))%5 for t in reversed(range(len(events)))])


def upper(i):
    j = task(i)
    groups = [g for g in phases(i) if g!="offline"]
    cases = [x for g in groups for x in pairs(i,g)]
    it = planning(cases) if i[0]=="P" else (sky(j.make(s,m).events) for m,s,_ in cases)
    d = {}
    for g in groups:
        rows = []
        for m,s,_ in pairs(i,g):
            rec = next(it)
            game = j.make(s,m)
            for a in rec["actions"]:
                game.step(a)
            check(game.score==rec["score"] and game.status!="playing","witness")
            rows.append(dict(**rec,possible=game.status=="won"))
        d[g] = rows
    check(next(it,None)==None,"extra witness")
    return d


def imitation(i,mode,v):
    data = records(i,"blind",v)
    out = []
    j = task(i)
    for idx,((m,s,_),r) in enumerate(zip(pairs(i,"blind"),data,strict=True)):
        if m!=mode:
            continue
        game = j.make(s,m)
        expert = []
        for a in r["actions"]:
            expert.append(game.expert())
            try:
                game.step(a)
            except ValueError:
                break
        matches = sum(a==b for a,b in zip(r["actions"],expert))
        out.append(dict(index=idx,hits=matches,steps=len(expert),expert=expert,won=r["status"]=="won"))
    return out


def information(i):
    # Only training prefixes. One unit per prefix, shared futures and fixed continuation.
    chosen = selection(i)["best"]["A"]
    judge = task(i)
    spec = importlib.util.spec_from_file_location("greedy",src(i,BASE))
    greedy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(greedy)
    result = []
    for idx,(m,seed,_) in enumerate(pairs(i,"train")[:80]):
        x,y = (records(i,"train",v)[idx]["actions"] for v in (BASE,chosen))
        diff = next((k for k,(a,b) in enumerate(zip(x,y)) if a!=b),None)
        if diff is None or diff>=6:
            continue
        visible = judge.make(seed,m).events[:diff+3]
        wins = []
        for trial in range(256):
            events = judge.make(-2000000000000-idx*256-trial,m).events
            outcomes = []
            for a in (x[diff],y[diff]):
                b = judge.make(seed,m)
                b.events = visible+events[len(visible):]
                for u in x[:diff]+[a]:
                    b.step(u)
                while b.status=="playing":
                    b.step(greedy.decide(b.image())[0])
                outcomes.append(int(b.status=="won"))
            wins.append(outcomes)
        old,new = map(sum,zip(*wins))
        result.append(dict(train=idx,turn=diff+1,actions=[x[diff],y[diff]],old=old,new=new,
                           pp=(new-old)*100/len(wins),trials=wins))
        if len(result)==8:
            break
    return result


def diagnostics(i):
    d = {}
    if i.startswith("I"):
        all_data = {}
        for mode in MODES:
            d[mode] = {}
            for v in selection(i)["blind"]:
                cases = imitation(i,mode,v)
                all_data.setdefault(mode,{})[v] = cases
                examples = [r["index"] for r in cases if r["won"] and r["hits"]!=r["steps"]]
                d[mode][v] = dict(hits=sum(r["hits"] for r in cases),steps=sum(r["steps"] for r in cases),
                                  success_different=len(examples),examples=examples[:3])
        obj(root(i)/"agreement.json",all_data)
    else:
        ceilings = upper(i)
        obj(root(i)/"maxima.json",ceilings)
        for g,versions in phases(i).items():
            d[g] = {}
            for v in versions:
                entries = list(zip(ceilings[g],records(i,g,v),strict=True))
                check(all(r["score"]<=u["score"] for u,r in entries),"upper bound exceeded")
                d[g][v] = {}
                for mode in MODES:
                    items = [(u,r) for u,r in entries if r["variant"]==mode]
                    if items:
                        d[g][v][mode] = dict(n=len(items),possible=sum(u["possible"] for u,r in items),
                          missed=sum(u["possible"] and r["status"]!="won" for u,r in items),
                          optimum=sum(u["score"]==r["score"] for u,r in items),
                          deficit=sum(u["score"]-r["score"] for u,r in items))
        if i[0]=="S":
            obj(root(i)/"prefix.json",information(i))
    obj(root(i)/"diagnosis.json",d)
    print(i,"diagnosed",flush=True)


if __name__=="__main__":
    receipt("freeze")
    check((ROOT/"summary.json").exists(),"run after blind scoring")
    for i in IDS:
        diagnostics(i)
