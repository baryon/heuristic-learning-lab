"""Exhaust every possible replacement on the development failures, post seal."""
from pathlib import Path
import sys
from collections import Counter
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import accounts,actions,dossier,worker_run,trigger,read,persist
from confirm import pack,unpack
from oracle import solve,model

OUT=HERE/"branches"


def first(a,b):
    return next((i for i,(s,t) in enumerate(zip(a,b)) if s!=t),None)


def execute(k,p,original,t,u):
    r=dict(time=time.time(),charge=1,t=t,u=u)
    try:
        r["run"]=worker_run(k,p,override=(t,u),expected=original)
    except Exception as exc:
        r["error"]=repr(exc)
    return dict(**r,end=time.time())


def stable(run):
    return {key:run[key] for key in ("tape","row","actual")}


def scan(create=False,replay=False):
    table=[]
    counts=Counter()
    if create:
        OUT.mkdir()
    for name in accounts():
        k=name[0]
        d=dossier(name)
        claim=d.get("receipt.json",{}).get("body",{}).get("claim")
        records=sorted(d["ledger.json"].values(),key=lambda r:r["sequence"])
        for r in records:
            if not trigger(r):
                continue
            idx=r["body"]["id"]
            path=OUT/f"{name}-{idx}.json.gz"
            p=r["body"]["b"]
            seq=actions(r["b"])
            interventions=[(t,u) for t,a in enumerate(seq) for u in range(model(k,p)[2]) if a!=u]
            if create:
                pack(path,[execute(k,p,r["b"],t,u) for t,u in interventions])
            trials=unpack(path)
            assert interventions==[(v["t"],v["u"]) for v in trials]
            feasible=solve(k,p,seq)
            success=[]
            played=[]
            for v in trials:
                t,u=v["t"],v["u"]
                assert v["charge"]==1 and v["time"]<=v["end"]
                if "error" in v:
                    counts["error"]+=1
                    continue
                run=v["run"]
                assert run["actual"][t]==u and run["tape"][:t+1]==r["b"]["tape"][:t+1]
                assert [i for i,(a,b) in enumerate(zip(actions(run),run["actual"])) if a!=b]==[t]
                if replay:
                    assert stable(run)==stable(worker_run(k,p,override=(t,u),expected=r["b"]))
                counts[run["row"]["status"]]+=1
                if run["row"]["status"]=="won":
                    assert feasible["solvable"] and t<=feasible["loss"]
                    success.append([t,u])
                for entry in records:
                    m=entry["body"]
                    if (entry["charge"]==1 and entry["state"]=="done" and
                            (m["source"],m["t"],m["u"])==(idx,t,u)):
                        assert stable(run)==stable(entry["b"])
                        played.append(m["id"])
            steps=sorted({t for t,u in success})
            delta=first(actions(r["a"]),seq)
            row=dict(name=name,id=idx,**feasible,first=delta,steps=steps,winners=success,
                     tested=sorted(played),last=steps[-1] if steps else None,branches=len(trials))
            if claim and claim.get("id")==idx:
                row["submitted"]=claim.get("t")
            table.append(row)
    return dict(counts=dict(counts),rows=table)


if __name__=="__main__":
    out=HERE/"probe.json"
    data=scan("--run" in sys.argv,"--replay" in sys.argv)
    if "--run" in sys.argv:
        persist(out,data)
    assert data==read(out)
    print("branches",data["counts"],"triggers",len(data["rows"]))
