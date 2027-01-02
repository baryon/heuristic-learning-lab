"""Rebuild packets and replay public samples from the committed journal."""
from collections import Counter
from pathlib import Path
import base64
import hashlib
import json
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import desk
import lab
import oracle
import execute
import select48
from lab import read,task,digest,KEYS,load_gz,runtime,play

cost=Counter()


def normalize(s):
    return "\n".join(v.rstrip() for v in s.rstrip().splitlines())+"\n"


def journal(kind,n,packet):
    folder="authors" if kind=="author" else "pickers"
    d=lab.dossier(folder,n)
    assert packet==d["packet.json"]
    work={}
    records=[v for k,v in sorted(d.items()) if k.startswith("call-")]
    count,seconds=desk.LIMITS[kind]
    assert 0<len(records)<=count
    start=end=records[0]["time"]
    for i,r in enumerate(records):
        assert r["sent"]==digest(dict(packet,**work))
        assert end<=r["time"]<=r["end"] and r["time"]-start<=seconds
        end=r["end"]
        assert len(r["code"].encode())<=40000
        if "witness" in r:
            w=r["witness"]
            assert w["uid"]==1000 and w["net"]==["lo"] and not w["env"]
            assert set(w["mounts"])=={"rootfs","proc","sysfs","devtmpfs"}
            assert all(s.startswith("loop") for s in w["block"])
            assert len(r["log"])<=14000 and r["time"]<=r["received"]<=end
            cost["guest"]+=1
        if "error" in r:
            cost["error"]+=1
        else:
            assert "witness" in r
        work=r["work"]
        assert set(work)<=desk.FILES[kind]
        assert sum(len(v.encode()) for v in work.values())<=80000
    assert d["closed"]==digest(work) and records[-1]["log"].strip()=="SEAL"
    root=task(n[-1]) if kind=="author" else HERE/"pickers"/n
    for f,v in work.items():
        if f!="scratch.py":
            assert (root/f).read_text()==normalize(v)
    print(n,len(records),"entries",round(end-start,1),"s")
    return end


def preflight(replay):
    assert lab.inputs()==read(HERE/"inputs.json")
    arms=read(HERE/"arms.json")
    for k in KEYS:
        assert sorted(arms[k+i] for i in "01")==["B","C"]
        journal("author","set"+k,dict(brief=(HERE/"author.md").read_text()+desk.DIRECTION[k]))
        m=lab.module(k)
        assert m.ACTIONS in (2,3) and 1<=m.info["limit"]<=10
        rng=random.Random(480100+ord(k))
        seen=set()
        data=load_gz(HERE/f"examples/{k}.json.gz")
        assert len(data["cases"])==16
        for p,r in zip(lab.scenes(k,rng,16,seen),data["cases"]):
            g=m.Game(p.copy())
            assert g.case_id=="".join(map(str,p))
            for bad in (m.ACTIONS,True,None,1.5,-1):
                frame=g.image()
                try:
                    g.step(bad)
                except ValueError:
                    assert g.image()==frame and g.status=="playing"
                else:
                    raise AssertionError("invalid action")
            lab.check_run(k,p,"baseline",r,replay)
            for b,a,why in r["tape"]:
                assert g.image()==base64.b64decode(b) and type(a) is int and a in range(m.ACTIONS)
                g.step(a)
            assert g.status==r["row"]["status"] and g.score==r["row"]["score"]
        idx=next(i for i,r in enumerate(data["cases"]) if r["row"]["status"]=="lost")
        assert idx==data["index"]
        lab.neighbor_runs(k,data["cases"][idx]["p"],rng,seen,data["adj"],replay)
        cost["examples"]+=len(seen)


def bank(replay):
    for k in KEYS:
        records=lab.scene_bank(k,replay=replay)
        cost["main"]+=len(records)
        cost["neighbors"]+=sum(len(r.get("neighbors",[])) for r in records)
        cost["failures"]+=len(lab.failures(k))
        print(k,"failures",len(lab.failures(k)))


def describe(replay):
    final=max(journal("picker",n,lab.packet(n)) for n in read(HERE/"arms.json"))
    choices=select48.predictions(replay=replay)
    assert set(choices)=={r["id"] for k in KEYS for r in lab.failures(k)}
    assert all(v["at"]>=final for item in choices.values() for v in item.values())
    execute.run(replay=replay)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    replay="--replay" in sys.argv
    preflight(replay)
    if "--setup" not in sys.argv:
        bank(replay)
        oracle.main(False,replay)
        if "--bank" not in sys.argv:
            describe(replay)
    print("replayed" if replay else "verified",dict(cost))
