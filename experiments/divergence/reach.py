"""Secondary benchmark from the public rules only. No author code in the search."""
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from confirm import dossier, first, actions
from lab import trigger, task, runtime, read

ORDERS=[(3,0,0),(0,3,0),(0,0,3),(2,1,0),(0,2,1),(1,0,2),(2,0,1),(1,2,0),(0,1,2),(1,1,1)]
MARKS=list(combinations_with_replacement(range(4),2))


def problem(k,p):
    if k=="S":
        start=((2,2,2),-1)
        def step(state,t,u):
            stocks,last=state
            want=ORDERS[p[t-2]] if t>=2 else (0,0,0)
            after=tuple(min(6,n+(4 if last==u else 2)*(u==i))-want[i] for i,n in enumerate(stocks))
            return (after,u) if min(after)>=0 else None
        def done(state,t):
            return t==12
        return start,step,done,range(3),12
    start=(0,(0,)*5)
    def step(state,t,u):
        loc,depth=state
        if u<2:
            return max(0,min(3,loc+2*u-1)),depth
        box=u-2
        used=depth[box]
        if used==2 or loc not in MARKS[p[box*2+used]]:
            return state
        return loc,depth[:box]+(used+1,)+depth[box+1:]
    def done(state,t):
        return sum(state[1])==10
    return start,step,done,range(7),16


def diagnose(k,p,trace):
    start,step,goal,allowed,limit=problem(k,p)

    @lru_cache(None)
    def plan(state,t):
        if state is None:
            return None
        if goal(state,t):
            return ()
        if t==limit:
            return None
        if k=="M" and t+10-sum(state[1])>limit:
            return None
        for u in allowed:
            child=step(state,t,u)
            if child==state and k=="M":
                continue
            tail=plan(child,t+1)
            if tail is not None:
                return (u,)+tail
        return None

    position=start
    if plan(start,0) is None:
        return dict(solvable=False,loss=None)
    for t,act in enumerate(trace):
        nxt=step(position,t,act)
        if plan(nxt,t+1) is None:
            options=[]
            for u in allowed:
                path=plan(step(position,t,u),t+1)
                if path is not None:
                    witness=trace[:t]+[u]+list(path)
                    # Check the alternative in the original environment.
                    game=runtime.load_task(task(k)).Game(p.copy())
                    for a in witness:
                        game.step(a)
                    assert game.status=="won"
                    options.append(witness)
            assert options
            return dict(solvable=True,loss=t,chosen=act,winning=[w[t] for w in options],alternative=options[0])
        position=nxt
    assert goal(position,len(trace))
    return dict(solvable=True,loss=None)


def compute():
    rows=[]
    for name in sorted(read(ROOT/"allocation.json")):
        k=name[0]
        for item in sorted(dossier(name)["ledger.json"].values(),key=lambda v:v["sequence"]):
            if item["state"]!="done":continue
            a,b=actions(item["a"]),actions(item["b"])
            delta=first(a,b)
            record=dict(who=name,id=item["body"]["id"],trigger=trigger(item),first=delta)
            for s,trace in zip("ab",(a,b)):
                row=diagnose(k,item["body"][s],trace)
                if item[s]["row"]["status"]=="won":
                    assert row["solvable"] and row["loss"] is None
                else:
                    assert not row["solvable"] or row["loss"] is not None
                record[s]=row
            if trigger(item):
                t=record["b"]["loss"]
                record["relation"]=("unsolvable" if t is None else "same-actions" if delta is None
                                    else "before" if delta<t else "after" if delta>t else "coincides")
            rows.append(record)
    return rows


if __name__=="__main__":
    print(json.dumps(compute(),ensure_ascii=False,indent=2))
