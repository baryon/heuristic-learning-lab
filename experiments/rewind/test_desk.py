"""Fixtures only. Do not send to role desks."""
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lab
from lab import offer, ledger, process, digest, trigger, test_guard


def fake(k,p):
    calls.append(p.copy())
    assert any(v["state"].startswith("started") for v in ledger(d).values())
    if p[1]==7:
        raise TimeoutError()
    return dict(row={"status":"won" if p[0]==0 else "lost"},tape=[["AQID",0,"why"]])


if __name__=="__main__":
    assert lab.runtime.__file__.endswith("learn-observable-task/scripts/run.py")
    calls=[]
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        m=dict(id=1,a=[0]*10,b=[1]+[0]*9,prediction="p",refute="f")
        submit=lambda x:offer(d,"Z",x,fake)
        r=submit(m)
        assert trigger(ledger(d)["1"]) and submit(m)==r and len(calls)==2
        assert submit(dict(m,prediction="new"))=={"error":"conflict"}
        assert submit(dict(m,id=2,b=[False]*10))["state"]=="invalid"
        bad=dict(m,id=3,b=[0,7]+[0]*8)
        assert submit(bad)["state"]=="interrupted" and submit(bad)["state"]=="interrupted"
        assert len(calls)==4
        assert "a" in ledger(d)["3"] and "b" not in ledger(d)["3"]
        change=dict(id=4,source=1,t=0,u=1,prediction="p",refute="f")
        with patch.object(lab.runtime,"load_task",return_value=SimpleNamespace(ACTIONS=2)), patch.object(
                lab,"worker_run",return_value=dict(row={"status":"won"},actual=[1],tape=[["AQID",0,"why"]])) as fn:
            s=submit(change)
            assert s["b"]["actual"]==[1] and s["b"]["trace"][0][1]==0
            assert submit(change)==s and fn.call_count==1
            assert submit(dict(change,id=5,u=0))["state"]=="invalid"
        for i in range(6,12):
            assert submit(dict(m,id=i))["state"]=="done"
        assert submit(dict(change,id=12))==dict(error="budget")
        assert sum(v["charge"] for v in ledger(d).values())==20
        assert len(json.loads(lab.history(d)))==11
        obj=dict(claim=None,report="empty")
        file={"seal.json":json.dumps(obj)}
        assert process(d,"Z",file,False)==process(d,"Z",file,False)==dict(receipt=digest(obj))
        assert process(d,"Z",{"seal.json":"{}"},False)==dict(error="sealed")
    assert test_guard([[0,"ge",3],[1,"ne",30]],bytes([3,15]))
    assert not test_guard([[0,"eq",4]],bytes([3]))
    print("OK: precharge, invalid, interruption, conflict, one override, exhaustion, independent seal, guards")
