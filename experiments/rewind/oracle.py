"""Independent feasibility checks. Neither the desk nor the reviewers use these."""
from functools import lru_cache
from pathlib import Path
import base64
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import runtime, task, actions, read, KEYS


def model(k,p):
    if k=="A":
        lanes=[p[:4],p[4:7],p[7:]]
        def start():
            return (0,0,0),0,-1,32
        def next_state(i,s,a):
            indices,head,last,left=s
            j=indices[a]
            if j>=len(lanes[a]):
                return None  # A missed part costs an irreplaceable turn.
            target=lanes[a][j]
            cost=abs(head-target)+int(last>=0 and a!=last)
            if cost+9-target>left:
                return None
            idx=list(indices)
            idx[a]+=1
            return (tuple(idx),target,a,left-cost)
        return start(),next_state,3
    if k=="K":
        def next_state(i,s,a):
            shelves,left=s
            key=p[i]%5
            if key in shelves:
                return s
            left-=1+2*(p[i]//5)
            if left<0:
                return None
            both=list(shelves)
            if a<2:
                both[a]=key
            return (tuple(both),left)
        return ((0,1),9),next_state,3
    assert k=="L"
    def next_state(i,s,a):
        height=3+p[i]%5
        offset=0 if p[i]<5 else height-2
        levels,marks=s
        for y in range(levels[a],30-height):
            hits={y+offset,y+offset+1}
            if not hits.intersection(marks):
                depth=list(levels)
                depth[a]=y+height
                return tuple(depth),marks.union(hits)
        return None
    return ((0,0),frozenset()),next_state,2


def solve(k,p,trace):
    initial,step,n=model(k,p)

    @lru_cache(None)
    def path(i,s):
        if s is None:
            return None
        if i==10:
            return ()
        for a in range(n):
            tail=path(i+1,step(i,s,a))
            if tail is not None:
                return (a,)+tail
        return None

    if path(0,initial) is None:
        return dict(solvable=False,loss=None)
    state=initial
    for i,act in enumerate(trace):
        following=step(i,state,act)
        if path(i+1,following) is None:
            plan=trace[:i]+list(path(i,state))
            game=runtime.load_task(task(k)).Game(p.copy())
            for a in plan:
                game.step(a)
            assert plan[i]!=act and game.status=="won"
            return dict(solvable=True,loss=i,path=plan)
        state=following
    assert len(trace)==10
    return dict(solvable=True,loss=None)


def check(k,row):
    module=runtime.load_task(task(k))
    p=row["params"]
    assert module.ACTIONS==model(k,p)[2]
    for policy in ("baseline","reference"):
        game=module.Game(p.copy())
        original=game.image()
        for bad in (-1,True,module.ACTIONS,1.5,"0"):
            try:
                game.step(bad)
            except ValueError:
                assert original==game.image()
            else:
                raise AssertionError("accepted invalid action")
        item=row[policy]
        for im,move,_ in item["tape"]:
            assert game.image()==base64.b64decode(im)
            game.step(move)
        assert item["row"]["mode"]=="seccomp"
        assert (game.status,game.score)==(item["row"]["status"],item["row"]["score"])
        test=solve(k,p,actions(item))
        assert test["solvable"]==(row["reference"]["row"]["status"]=="won")
        assert (test["solvable"] and test["loss"] is None)==(game.status=="won")


if __name__=="__main__":
    for k in KEYS:
        cases=read(HERE/f"checks/{k}.json")
        for case in cases:
            check(k,case)
        print(k,len(cases),"checked")
