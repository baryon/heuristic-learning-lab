"""No role receives these fixtures."""
from pathlib import Path
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import desk
from lab import runtime,offer,history,ledger,process,encode,read


if __name__=="__main__":
    assert runtime.__file__.endswith("/learn-observable-task/scripts/run.py")
    assert set(desk.FILES["dev"]).isdisjoint({"baseline.py","rules.md","judge.py","reference.py"})
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        calls=[]
        def fake(k,p):
            calls.append(p)
            assert any(v["state"].startswith("started-") for v in ledger(d).values())
            if p[1]==7:
                raise TimeoutError
            return dict(row={"status":"won" if p[0]==0 else "lost"},tape=[])
        m=dict(id=1,a=[0]*10,b=[1]+[0]*9,prediction="p",refute="f")
        r=offer(d,"Z",m,fake)
        assert r["state"]=="done"
        assert offer(d,"Z",m,fake)==r
        assert offer(d,"Z",dict(m,refute="new"),fake)==dict(error="conflict")
        assert len(calls)==2
        assert offer(d,"Z",dict(m,id=2,b=[False]*10),fake)["state"]=="invalid"
        assert offer(d,"Z",dict(m,id=3,b=[0,7]+[0]*8),fake)==dict(id=3,state="interrupted")
        assert offer(d,"Z",dict(m,id=3,b=[0,7]+[0]*8),fake)==dict(id=3,state="interrupted")
        assert len(calls)==4
        for i in range(4,13):
            offer(d,"Z",dict(m,id=i),fake)
        assert len(ledger(d))==12
        body={"seal.json":encode(dict(claims=[],report="empty"))}
        receipt=process(d,"Z",body,False)
        assert "receipt" in receipt and process(d,"Z",body,False)==receipt
        assert process(d,"Z",dict(body,**{"seal.json":"{}"}),False)=={"error":"sealed"}
        assert len(calls)==22
        print("OK: bound RGB runtime, precharge, half-pair, validation, conflict, receipt after 12 charges")
