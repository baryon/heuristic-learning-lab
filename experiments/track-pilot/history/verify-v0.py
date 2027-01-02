"""Reconstruct the pilot evidence from an exported tree, with optional RGB-only replay."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse
import base64
import gzip
import json
import shutil
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from pairs import Account, digest, encode, read, signature, handout, frozen, valid
from audit import inspect, prepare, stats, CONTROLS, sha, evidence
from metrics import difference, side, layout

DESIGN=ROOT.parent/"track-design"


def acceptance():
    checks=ROOT/"checks"
    archive=json.loads(gzip.decompress((checks/"delivery.json.gz").read_bytes()))
    for route,n in [("model",6),("code",0),("hybrid",1408)]:
        receipt=read(checks/(route+".json"))
        assert receipt==json.loads(base64.b64decode(archive[route+"/evidence/receipt.json"]))
        assert receipt["weights"]["parameters"]==n
        for mode in ("standard","stress"):
            assert receipt[mode]["matched"]==3
            events=json.loads(base64.b64decode(archive[f"{route}/evidence/{mode}/episodes.json"]))
            assert len(events["results"])==3
            assert sum(r["status"]=="won" for r in events["results"])==receipt[mode]["wins"]
    other=read(ROOT.parents[1]/"docs/audits/T45-Webots/summary.json")
    other["pen_simulation"]=None
    assert read(checks/"audit.json")==other
    for line in (checks/"baseline.log").read_text().splitlines()[2:]:
        h,filename=line.split()
        assert sha(DESIGN/filename)==h
    mock=ROOT/"mock"
    results=read(mock/"results.json")
    assert len(results)==14 and results["reopen"]==results["receipt"]
    assert results["half-retry"]["state"]=="started-b" and results["half-read"]["error"]=="unavailable"
    assert results["quota"]["error"]=="closed" and results["conflict"]["error"]=="conflict"
    items=read(mock/"alpha/ledger.json")["attempts"]
    assert len(items)==6 and all(v["charge"]==1 for v in items.values())
    assert len((mock/"alpha/invocations.jsonl").read_text().splitlines())==10
    assert list(items["5"]["sides"])==["a"]
    probes=read(mock/"probes.json")
    assert len(probes)==3
    for i,v in enumerate(probes):
        witness(v["response"]["witness"])
        assert "Traceback" not in v["response"]["log"]
        assert ("restored quartz" in v["response"]["log"])==(i==2)


def witness(w):
    assert w["uid"]==1000 and w["net"]==["lo"] and w["env"]==0
    assert set(w["mounts"])=={"rootfs","proc","sysfs","devtmpfs"}
    assert all(t.startswith("loop") for t in w["block"])


def controls(d,template,project):
    total=[]
    for tag,driver,s,status in CONTROLS:
        r=read(d/f"{tag}.json")
        old=read(DESIGN/f"controls/{tag}.json")
        assert r["score"]==old["score"] and r["files"]["rgb.raw"]==old["files"]["rgb.raw"]
        assert r["driver"]==driver and status==r["score"]["status"]
        assert read(d/f"{tag}.charge.json")["charge"]==1
        inspect(d,r,s,template,project,False,True)
        total.append(r)
    return costs(total)


def costs(records):
    return dict(runs=len(records),steps=sum(r["score"]["step"] for r in records),
                frames=sum(r["score"]["frames"] for r in records),
                seconds=round(sum(r["wall_s"] for r in records),4),
                setup=round(sum(r["setup_s"] for r in records),4),
                archive=round(sum(r["archive_s"] for r in records),4),
                raw=sum(r["raw"] for r in records),compressed=sum(r["compressed"] for r in records),
                median_p95=stats([r["wall_s"] for r in records]) if records else [])


def verify_calls(folder,k,ledger):
    meta=read(folder/"seal.json")
    for name,h in meta["inputs"].items():
        assert sha(folder/name)==h,name
    assert read(folder/"packet.json")==handout(k)
    logs=json.loads(gzip.decompress((folder/"calls.json.gz").read_bytes()))
    calls=[json.loads(logs[key]) for key in sorted(logs)]
    assert len(calls)==meta["calls"]<=33
    processed={}
    work={}
    view=None
    incidents=[]
    start=calls[0]["time"]
    for i,c in enumerate(calls):
        assert c["time"]-start<=1800
        data=read(folder/"packet.json")
        data["history.json"]=encode([Account.answer(None,row) for row in processed.values()])
        if view:
            data["view.json"]=view
        assert c["sent"]=={name:signature(b) for name,b in {**data,**work}.items()},(k,i)
        if "incident" in c:
            incidents.append([i,c["incident"]])
        if "witness" in c:
            witness(c["witness"])
        work=c["work"]
        view=c.get("view")
        req=c.get("request",{})
        if "pairs.json" in req and isinstance(c.get("reply"),list):
            assert i<32 and c["time"]-start<=1500
            for m,r in zip(json.loads(req["pairs.json"]),c["reply"]):
                if "error" in r:
                    continue
                key=str(m["id"])
                row=ledger["attempts"][key]
                assert m==row["body"] and row["sha"]==digest(m)
                assert r==Account.answer(None,row)
                if key not in processed:
                    assert row["sequence"]==len(processed)+1
                    assert c["received"]<=row["time"]<=row["end"]<=c["end"]
                    processed[key]=row
        if "fetch.json" in req and view:
            from broker import visible
            a,b,n=json.loads(req["fetch.json"])
            row=processed.get(str(a))
            v=visible(folder,read(folder/(row["sides"][b]["tag"]+".json")),n) if row and row["state"]=="done" else {"error":"unavailable"}
            assert encode(v)==view
    assert processed==ledger["attempts"]
    receipt,=ledger["receipts"]
    assert receipt["sha"]==meta["receipt"]==digest([receipt["body"],receipt["source"]])
    assert json.loads(calls[-1]["request"]["seal.json"])==receipt["body"]
    assert calls[-1]["reply"]=={"receipt":receipt["sha"]}
    assert receipt["source"]==work.get("generator.py","")
    return dict(calls=len(calls),elapsed=round(receipt["time"]-start,2),incidents=incidents,
                guest_errors=[i for i,c in enumerate(calls) if "Traceback" in c.get("log","")])


def pilot(folder,k,template,project):
    ledger=read(folder/"ledger.json")
    assert ledger["account"]==k and len(ledger["attempts"])<=ledger["limit"]==24
    info=verify_calls(folder,k,ledger)
    output={}
    records=[]
    seen={name:defaultdict(list) for name in ("geometry","scene","rgb","wheels")}
    for p in (DESIGN/"scenes").glob(k+"*.json"):
        g,s=layout(read(p))
        seen["geometry"][g].append(p.stem)
        seen["scene"][s].append(p.stem)
        seen["rgb"][read(DESIGN/f"public/{p.stem}-candidate-1.json")["files"]["rgb.raw"]].append(p.stem)
    for tier in ("core","extra"):
        summary=Counter()
        for row in sorted(ledger["attempts"].values(),key=lambda x:x["sequence"]):
            m=row["body"]
            if (tier=="core")!=(m["id"]<=20):
                continue
            summary["attempts"]+=1
            assert row["inputs"]==[digest(m[s]) for s in "ab"]
            assert row["charge"]==1 and row["slots"]==2
            v=output[str(m["id"])]=dict(tier=tier,state=row["state"])
            if row["state"]=="invalid":
                try:
                    valid(k,m)
                except (KeyError,ValueError,OverflowError,TypeError):
                    summary["invalid"]+=1
                    continue
                raise AssertionError("accepted an invalid charge")
            valid(k,m)
            signals=[]
            for letter in "ab":
                if letter not in row["sides"]:
                    continue
                expected=row["sides"][letter]
                tag=expected["tag"]
                assert tag==f"{k}{m['id']:02d}{letter}"
                r=read(folder/(tag+".json"))
                assert r["tag"]==tag and r["driver"]=="candidate"
                for key in ("frames","result"):
                    assert expected[key]==r["score"]["status" if key=="result" else key]
                gap=inspect(folder,r,m[letter],template,project)
                records.append(r)
                a,data=side(folder,r,m[letter],gap)
                for key in seen:
                    seen[key][a[key]].append(tag)
                v[letter]=a
                signals.append(data)
                summary["runs"]+=1
                summary[a["result"]]+=1
            if row["state"]!="done":
                summary["interrupted"]+=1
                continue
            assert len(signals)==2
            v["diff"]=difference(*signals)
            v["trigger"]=v["a"]["result"]=="pass" and v["b"]["result"]!="pass"
            summary["complete"]+=1
            summary["triggers"]+=int(v["trigger"])
            for key,value in v["diff"]["first"].items():
                summary["different_"+key]+=int(value is not None)
        info[tier]=dict(summary)
    claims=ledger["receipts"][0]["body"]["claims"]
    assert len(claims)<=2 and all(output[str(item["id"])]["trigger"] for item in claims)
    info["claims"]=[c["id"] for c in claims]
    info["cost"]=costs(records)
    info["groups"]={key:[sorted(tags) for tags in table.values() if len(tags)>1]
                    for key,table in seen.items()}
    return {"summary":info,"pairs":output}


def main(src,base):
    frozen()
    acceptance()
    with tempfile.TemporaryDirectory() as tmp:
        project=template=None
        if src:
            pin=Path(tmp)/"pin"
            prepare(src,pin)
            project=Path(tmp)/"private"
            project.mkdir()
            shutil.copyfile(pin/"sim/execute.py",project/"execute.py")
            template=(src/"sim/worlds/stock.wbt").read_text()
        out=dict(controls=controls(ROOT/"controls",template,project))
        if base:
            for k in "GV":
                out[k]=pilot(base/k,k,template,project)
        print(json.dumps(out,sort_keys=True,indent=2))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("do not disable assertions")
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path)
    p.add_argument("--control-only",action="store_true")
    p.add_argument("--base",type=Path,default=ROOT/"public")
    args=p.parse_args()
    main(args.src,None if args.control_only else args.base)
