"""Nonexperimental fixtures for the prediction/validation boundary."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from select48 import FIXED,decide,validate
from lab import stream,variants,scenes


if __name__=="__main__":
    case=dict(failed=dict(p=[0]*10,steps=[[[12],0,"原建议"],[[13],1,"第二步"]]),
              control=None,n=2)
    baseline="_fallback=[0,1]\n"+FIXED
    default=decide(baseline,case)
    assert default["mode"]=="seccomp" and "error" not in default
    assert default["choice"]["t"]==0 and default["choice"]["u"]==1
    for field,bad,code in [("u",0,"action"),("u",True,"action"),("t",-1,"step"),
                           ("prob",1.2,"probability"),("solvable",1,"prediction"),("why","","prediction")]:
        assert validate(dict(default["choice"],**{field:bad}),case)==code
    case["control"]=dict(p=[1]+[0]*9,steps=[[[32],0,"同"],[[18],0,"分歧"]])
    picked=decide(baseline,case)["choice"]
    assert picked["t"]==1 and picked["u"]==0
    assert validate({"t":0,"u":1},case)=="keys"
    case["control"]["steps"].pop()
    assert decide(baseline,case)["choice"]==default["choice"]
    rng=stream(10,"Q","uniform")
    seen=set()
    develop=scenes("Q",rng,16,seen)
    primary=scenes("Q",rng,48,seen)
    assert len(seen)==64
    for row in primary:
        for j,x in enumerate(variants(row,rng,seen)):
            assert sum(a!=b for a,b in zip(x,row))==1
            if j==5:
                break
    assert len(seen)==64+48*6
    print("Fixture OK: distinct scenes, controls, fallback, early termination, invalid returns, seccomp")
