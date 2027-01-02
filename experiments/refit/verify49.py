"""Reconstruct and check every distributed packet, guest journal and field response."""
import json
from pathlib import Path
import sys
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import desk
import lab49 as lab
import station
import evaluate
from lab49 import KEYS,read,load,digest,encode

cost=Counter()


def archive(n):
    folder="authors" if n.startswith("set") else "developers"
    raw=load(HERE/f"{folder}/{n}.json.gz")
    return {f:json.loads(s) if f.endswith(".json") else s for f,s in raw.items()}


def entries(n):
    d=archive(n)
    return [r for f,r in sorted(d.items()) if f.startswith("call-")]


def audit(n,replay):
    author=n.startswith("set")
    d=archive(n)
    pack=({"brief":(HERE/"author.md").read_text()+desk.DIRECTION[n[-1]]}
          if author else station.packet(n))
    assert pack==d["packet.json"]
    old={}
    j=station.initial()
    calls=entries(n)
    limit,seconds=desk.LIMITS["author"] if author else (station.LIMIT,station.SECONDS)
    assert 0<len(calls)<=limit
    start=end=calls[0]["time"]
    for r in calls:
        sent=dict(pack,**old)
        if not author:
            sent["journal.json"]=encode(j)
        assert digest(sent)==r["sent"] and end<=r["time"]<=r["end"]
        assert r["time"]-start<=seconds and len(r["code"].encode())<=40000
        end=r["end"]
        if "witness" in r:
            w=r["witness"]
            assert w["uid"]==1000 and not w["env"] and w["net"]==["lo"]
            assert all(s.startswith("loop") for s in w["block"])
            assert set(w["mounts"])=={"rootfs","proc","devtmpfs","sysfs"}
            assert len(r["log"])<=14000 and r["time"]<=r["received"]<=end
            cost["guest"]+=1
        if r.get("error"):
            cost["errors"]+=1
        else:
            assert "witness" in r
        old=r["work"]
        assert set(old)<=(desk.FILES["author"] if author else station.WORK)
        assert sum(len(v.encode()) for v in old.values())<=80000
        if not author:
            if "request" in r and "error" not in r:
                req=r["request"]
                assert req==json.loads(r["raw"])
                j=station.advance(n,j,req,r,r["journal"],replay)
                assert len(r["costs"])==len(req["tests"])
                assert all(c["mode"]=="seccomp" for c in r["costs"])
            assert r["journal"]==j
    assert calls[-1]["log"].strip()=="SEAL" and "error" not in calls[-1]
    assert d["closed"]==digest(old)
    if not author:
        station.submit(old,j)
        assert sum(e["op"]=="lock" for e in j["events"])==1
        for i,run in enumerate(j["runs"]):
            assert i==run["id"]
            cost["edits" if "source" in run else "ordinary"]+=1
    root=lab.task(n[-1]) if author else HERE/"developers"/n
    for f,s in old.items():
        if f!="scratch.py":
            if author:
                s="\n".join(z.rstrip() for z in s.rstrip().splitlines())+"\n"
            assert (root/f).read_text()==s
    print(n,len(calls),round(end-start,1),"s",len(j["runs"]),"field runs")
    return end


def verify(stage,replay):
    assert read(HERE/"inputs.json")==lab.inputs()
    cfg=read(HERE/"assignment.json")
    for k in KEYS:
        assert cfg["change"][k] in (1,2)
        assert sorted(cfg["arms"][k+x] for x in "01")==["B","C"]
        audit("set"+k,False)
        lab.check_task(k,replay=replay)
    if stage!="setup":
        last=max(audit(n,replay) for n in cfg["arms"])
        if stage=="all":
            assert last<=read(HERE/"sealed.json")["time"]
            for split in ("validation","test"):
                evaluate.evaluate(split,replay=replay)
    print("replayed" if replay else "checked",dict(cost))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    verify("setup" if "--setup" in sys.argv else "roles" if "--roles" in sys.argv else "all","--replay" in sys.argv)
