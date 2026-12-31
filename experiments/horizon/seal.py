"""Capture locally ordered submissions and stage-specific receipts."""
import hashlib
import json
from pathlib import Path
import sys
import time
import secrets
import shutil

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
ROLES = "BC"


def check(ok,key):
    if not ok:
        raise ValueError(key)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:
        f.write(b)


def dump(p,data):
    write(p,(json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())


def files(stage):
    paths = (["protocol.md","brief.md","world.py","seal.py"] if stage==0 else
             ["trial.py","audit.py"]+[f"record/{r}/{f}" for r in ROLES for f in ("plan.py","note.md")])
    return {p:digest(ROOT/p) for p in paths}


def verify(stage):
    stamp = 0
    for j in range(stage+1):
        d = load(R/f"lock{j}.json")
        check(stamp<d["time"] and d["files"]==files(j),j)
        stamp = d["time"]
    return stamp


def capture(j,work):
    if j:
        verify(0)
        for r in ROLES:
            for name in ("plan.py","note.md"):
                write(R/r/name,(work/r/name).read_bytes())
    dump(R/f"lock{j}.json",dict(time=time.time_ns(),files=files(j)))
    if j==0:
        for r in ROLES:
            (work/r).mkdir()
            shutil.copyfile(ROOT/"brief.md",work/r/"brief.md")
    else:
        dump(R/"seed.json",dict(time=time.time_ns(),seed=secrets.randbits(63)))


if __name__=="__main__":
    capture(int(sys.argv[1]),Path(sys.argv[2]))
