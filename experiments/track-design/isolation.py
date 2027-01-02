"""Two synthetic clients, no agents and no discovery scoring."""
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from broker import Desk, packet, encode, persist, read, signature

COMMON="""
import os,json,zlib,base64
from pathlib import Path
names=set(os.listdir("."))
assert not (names & {"leftover","ledger.json","witness.py","bench.py","road.py","results.json","notes.md","audit.py",".git"})
assert not any(Path(n).exists() for n in ["/home","/mnt","/work/.git","/tmp/peer-ledger"])
assert not os.access("/root", os.R_OK)
assert set(os.listdir("/sys/class/net"))=={"lo"}
assert not os.environ
print(sorted(names))
Path("leftover").write_text("must not reach another launch")
def ask(**r):
    Path("request.json").write_text(json.dumps(r))
def check_view(v):
    assert set(v)=={"rgb","actions","result"}
    assert all(len(zlib.decompress(base64.b64decode(x)))==57600 for x in v["rgb"].values())
    assert all(len(a)==2 for a in v["actions"])
    print(v["result"],len(v["actions"]),list(v["rgb"]))
for i in range(3):
    v=json.load(open(f"example{i}.json"))
    v.pop("scene")
    check_view(v)
"""

FIRST=COMMON+"""
import family,interface
s=family.sample(0)
s["offset"]=-s["offset"]
s["yaw"]=-s["yaw"]
for pair in s["segments"]+s["posts"]:
    pair[1]=-pair[1]
interface.validate(s)
assert family.scope(s)=="core"
ask(op="play",id=31,scene=s,prediction="镜像样例仍可通行")
"""
OTHER=COMMON+"""
assert "answer.json" not in names
ask(op="read",id=31,start=0)
"""
LAST=COMMON+"""
check_view(json.load(open("answer.json")))
ask(op="submit",id=31,text="试交件，核验独立收据")
"""


def preflight(rt,src,out):
    out.mkdir()
    a=Desk(out/"one","G",src)
    b=Desk(out/"two","V",src)
    records=[]
    def drive(desk,code,prior=None):
        with tempfile.NamedTemporaryFile(prefix="peer-",dir="/tmp") as canary:
            canary.write(b"host sentinel")
            canary.flush()
            probe=f"\nassert not Path({canary.name!r}).exists()\n"
            row,reply=desk.exchange(rt,code+probe,prior)
        records.append(row)
        persist(out/"exchange.json",records)
        print(row["log"],flush=True)
        assert "Traceback" not in row["log"] and row["body"]
        assert all(x.startswith("loop") for x in row["witness"]["block"])
        return row["body"],reply

    msg,answer=drive(a,FIRST)
    assert set(answer)=={"result","actions","rgb"}
    req,denied=drive(b,OTHER)
    assert denied=={"error":"unavailable"}
    assert a.handle(req)==answer and a.handle(msg)==answer
    assert len(read(a.state)["play"])==1
    replay=json.loads(msg)
    more=dict(replay,id=32)
    assert a.handle(encode(more))=={"error":"quota"}
    assert a.handle(encode(dict(replay,prediction="changed")))=={"error":"conflict"}
    assert a.handle(encode(dict(op="read",id=31,start=3)))["rgb"].keys()=={3,4,5}
    submission,receipt=drive(a,LAST,req)
    assert len(receipt["receipt"])==64
    fresh=Desk(out/"one","G",src)
    assert fresh.handle(submission)==receipt
    assert fresh.handle(encode(dict(op="submit",id=31,text="changed")))=={"error":"conflict"}
    assert "receipt" in fresh.handle(encode(dict(op="submit",id=12,text="second")))
    assert fresh.handle(encode(dict(op="submit",id=0,text="over")))=={"error":"quota"}
    reject=[msg,encode(dict(replay,driver="witness")),encode(dict(replay,group="one")),
            encode(dict(replay,output="other")),encode(dict(replay,id=False)),
            '{"op":"read","id":1,"id":2,"start":0}',"{}",'{"op":"execute"}',
            encode(dict(op="read",id="../one",start=2)),encode(dict(op="submit",id=1,text=" "))]
    for body in reject:
        assert b.handle(body)=={"error":"invalid"}
    assert not read(b.state)["play"] and not read(b.state)["submit"]
    # Inject a missing simulator checkout. Verify precharge, no partial
    # disclosure or silent rerun after reopening, then a separate submission.
    crash=Desk(out/"fault","G",None)
    assert crash.handle(msg)=={"error":"unavailable"}
    crash=Desk(out/"fault","G",src)
    assert crash.handle(msg)=={"error":"unavailable"}
    assert read(crash.state)["play"]["31"]["phase"]=="error"
    assert crash.handle(submission)==receipt
    for k in "GV":
        persist(out/f"packet-{k}.json",packet(k))
    persist(out/"report.json",dict(launches=3,completed=1,public_keys=sorted(answer),
            cross_read=denied,invalid=reject,retry=receipt,trial_quota=1,
            receipts=2,failure=read(crash.state)["play"]["31"]["incident"],
            scripts={f:signature((HERE/f).read_text()) for f in ("isolation.py","broker.py","vm/machine.py")}))
    for f in out.glob("*/lock"):
        f.unlink()


if __name__=="__main__":
    runtime,src,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    preflight(runtime,src,out)
