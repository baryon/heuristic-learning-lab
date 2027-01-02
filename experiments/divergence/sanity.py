"""Check valid transitions, initial image, invalid actions and alternative paths."""
from pathlib import Path
from collections import Counter
import sys
import base64
import random
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reach import diagnose,problem
from lab import runtime,read,task
from confirm import actions


def check(k,row):
    p=row["params"]
    module=runtime.load_task(task(k))
    for policy in ("baseline","reference"):
        g=module.Game(p.copy())
        record=row[policy]
        before=g.image()
        for bad in (-1,9,True,"0",None):
            try:
                g.step(bad)
            except ValueError:
                assert g.image()==before and g.status=="playing"
            else:
                raise AssertionError("accepted invalid action")
        state,step,goal,allowed,limit=problem(k,p)
        for t,(im,move,reason) in enumerate(record["tape"]):
            rgb=base64.b64decode(im)
            assert rgb==g.image()
            assert move in allowed
            if k=="S":
                assert state[0]==tuple(v//40 for v in rgb[30:33]) and state[1]==rgb[34]//85-1
                assert t==rgb[33]//20
            else:
                loc,depth=state
                assert (16-t)*15==rgb[72]
                assert sum(depth)==g.score and any(rgb[60+3*loc:63+3*loc])
            state=step(state,t,move)
            g.step(move)
            if state is None:
                assert g.status=="lost"
            elif goal(state,t+1):
                assert g.status=="won"
            else:
                assert g.status==("lost" if t+1==limit else "playing")
        assert record["row"]["status"]==g.status and record["row"]["score"]==g.score
        assert record["row"]["mode"]=="seccomp"
    diagnosis=diagnose(k,p,actions(row["baseline"]))
    assert diagnosis["solvable"]==(row["reference"]["row"]["status"]=="won")
    return (row["baseline"]["row"]["status"],row["reference"]["row"]["status"])


if __name__=="__main__":
    for k in "SM":
        rows=read(HERE/f"checks/{k}.json")
        assert len(rows)==64
        rng=random.Random(460100+ord(k))
        for row in rows:
            assert row["params"]==[rng.randrange(10) for _ in range(10)]
        print(k,Counter(check(k,r) for r in rows))
