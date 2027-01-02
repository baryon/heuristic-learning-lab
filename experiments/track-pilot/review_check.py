"""Recreate exact reviewer packets, including order of sealed decisions."""
from pathlib import Path
import gzip
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from court import HERE, MATCH, NOTICE, anonymous, read, digest
from verify import witness

def verify():
    results=read(HERE/"repeats.json")
    proofs={}
    materials={"brief":MATCH+NOTICE,"sources.md":(HERE/"known.md").read_text()}
    last=0.
    panel=HERE/"review"
    for role in ["G","V","match"]:
        if role!="match" and not any(k[0]==role for k in results["claims"]):
            continue
        d=panel/role
        logs=json.loads(gzip.decompress((d/"archive.json.gz").read_bytes()))
        packet=json.loads(logs["packet.json"])
        if role=="match":
            assert packet==materials
        else:
            assert packet==anonymous(role,read(HERE/"repeats.json"),HERE/"confirm/runs")
        work={}
        calls=[json.loads(v) for k,v in sorted(logs.items()) if k.startswith("call-")]
        assert 0<len(calls)<=10
        assert calls[-1]["start"]-calls[0]["start"]<=600
        for call in calls:
            witness(call["witness"])
            assert digest({**packet,**work})==call["sent"]
            work=call["work"]
        assert calls[-1]["log"].strip()=="SEAL"
        assert work["verdict.md"].split()==(d/"verdict.md").read_text().split()
        if role!="match":
            last=max(last,calls[-1]["end"])
            materials["review-"+role+".md"]=(d/"verdict.md").read_text()
        else:
            assert calls[0]["start"]>last
        proofs[role]=dict(archive=digest(logs),calls=len(calls),
                          seconds=round(calls[-1]["end"]-calls[0]["start"],2))
    print(json.dumps(proofs,indent=2))


if __name__=="__main__":
    verify()
