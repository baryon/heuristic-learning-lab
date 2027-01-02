"""Offline integrity and data-minimization checks for the two dummy clients."""
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import inspect
from broker import packet, Desk, read, encode, signature


def verify(d):
    result=read(d/"report.json")
    for name,h in result["scripts"].items():
        assert signature((HERE/name).read_text())==h
    calls=read(d/"exchange.json")
    assert len(calls)==3
    one=read(d/"one/ledger.json")
    assert one["play"]["31"]["phase"]=="complete"
    assert one["submit"]["31"]["sha"]==result["retry"]["receipt"]
    assert len(one["submit"])==2 and len(one["play"])==1
    assert not read(d/"two/ledger.json")["play"]
    assert read(d/"fault/ledger.json")["play"]["31"]["phase"]=="error"
    run=read(d/"one/G-test-31.json")
    scene=one["play"]["31"]["body"]["scene"]
    inspect(d/"one",run,scene,None,None)
    from broker import visible
    response=visible(d/"one",run)
    assert sorted(response)==result["public_keys"]==["actions","result","rgb"]
    for i,(row,k) in enumerate(zip(calls,"GVG")):
        pkg=packet(k)
        assert read(d/f"packet-{k}.json")==pkg
        if i==2:
            pkg["answer.json"]=encode(response)
        assert row["sent"]=={n:signature(data) for n,data in pkg.items()}
        assert "Traceback" not in row["log"]
        assert set(row["witness"]["mounts"])=={"rootfs","sysfs","proc","devtmpfs"}
        assert row["witness"]["net"]==["lo"] and row["witness"]["uid"]==1000
        assert row["witness"]["env"]==0
        assert all(x.startswith("loop") for x in row["witness"]["block"])
    with tempfile.TemporaryDirectory() as tmp:
        peer=Desk(Path(tmp),"V",None)
        for body in result["invalid"]:
            assert peer.handle(body)=={"error":"invalid"}
        assert peer.handle(calls[1]["body"])==result["cross_read"]=={"error":"unavailable"}
        assert peer.handle(calls[2]["body"])==result["retry"]
    print("OK",len(calls),"VM records, 2 packets, mirrored run, 10 rejections, receipt and failure")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"isolation")
