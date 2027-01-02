"""Analytic fixtures for unequal task sizes, pairing, calibration and missing responses."""
from pathlib import Path
import math
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))

from stats import analysis,comparisons,divergence


def sample(i,solvable=True,minimum=1,winners="",hit="",bad=""):
    row=dict(id=i,group="absent",solvable=solvable,minimum=minimum,R=.25 if minimum==1 else 0)
    row.update(D_expected=row["R"])
    for a in "BCD":
        row[a]=dict(won=a in winners,hit=a in hit or a in winners,error=a in bad,
                    forecast=None if a in bad else True,prob=None if a in bad else .5,
                    latency_us=2,cold_us=3,play_us=4,steps=5)
    return row


if __name__=="__main__":
    rows=[sample("P0",winners="C",hit="B"),sample("P1",minimum=2),sample("P2",False,None,bad="B")]
    small=analysis(rows)
    assert small["solvable"]==2 and small["one"]==1
    assert small["pairs"]["CB"]=={"10":1,"11":0,"01":0,"00":1}
    assert small["B"]["errors"]==["P2"] and small["B"]["hit"]==1 and small["B"]["won"]==0
    assert small["C"]["false_positive"]==1 and small["B"]["false_positive"]==0
    assert small["C"]["brier"]==.25 and small["B"]["calibration"]["n"]==2
    single=analysis([sample("Q0",winners="C")])
    last=analysis([sample("W"+str(i),winners="C" if i==1 else "") for i in range(4)])
    res=comparisons({"P":small,"Q":single,"W":last})
    assert math.isclose(res["C-D"]["macro"],7/12) and res["C-B"]["p"]==.25
    assert res["C-D"]["leave_out"]["P"]==.625 and res["C-D"]["interval"]==[.25,1.]
    assert len(res["C-D"]["bootstrap"])==27 and len(res["C-B"]["null"])==8
    assert math.isclose(res["rates"]["one"]["C"],.75)
    r=dict(main=dict(tape=[["",0,""]]),fallback=[0,2],neighbors=[])
    assert divergence(r)==("absent",[0,2])
    r["neighbors"].append(dict(tape=[["",0,""],["",1,""]],row=dict(status="won")))
    assert divergence(r)==("same",[0,2])
    r["neighbors"][0]["tape"][0][1]=1
    assert divergence(r)==("different",[0,1])
    print("Paired-score fixtures OK: unequal tasks, exact signs, resampling, controls and missing values")
