"""Capture development inputs and locked submissions before drawing samples."""
import json
import secrets
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import N
ROOT = Path(__file__).resolve().parent
FLEET = ROOT.parent/"fleet"
import hashlib
ROLES = "BC"


def check(ok,key):
    if not ok:
        raise ValueError(key)


def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:
        f.write(b)


def load(p):
    return json.loads(p.read_bytes())


def dump(p,data):
    write(p,(json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


REC = ROOT/"record"


def skill(r):
    return FLEET/"record"/r/"skill.py"


def files(phase):
    if phase==0:
        return {**{f: digest(ROOT/f) for f in ("brief.md","protocol.md","world.py","setup.py")},
                "../fleet/world.py":digest(FLEET/"world.py"),
                **{f"../fleet/record/{r}/skill.py":digest(skill(r)) for r in ROLES}}
    return {"run.py":digest(ROOT/"run.py"),
            **{f"record/{r}/{k}":digest(REC/r/k) for r in ROLES for k in ("induce.py","note.md")}}


def seeds():
    a,b = (load(REC/f"lock{i}.json") for i in range(2))
    data = load(REC/"seeds.json")
    check(a["time"]<b["time"]<data["time"],"timeline")
    check(a["files"]==files(0) and b["files"]==files(1),"lock")
    check(len(set(data["items"]))==len(data["items"])==N,"seeds")
    return data["items"]


def capture(i,work):
    if i==1:
        for r in ROLES:
            for name in ("induce.py","note.md"):
                write(REC/r/name,(work/r/name).read_bytes())
    dump(REC/f"lock{i}.json",dict(time=time.time_ns(),files=files(i)))
    if i==0:
        for r in ROLES:
            (work/r).mkdir(exist_ok=True,parents=True)
            shutil.copyfile(ROOT/"brief.md",work/r/"brief.md")
            shutil.copyfile(skill(r),work/r/"skill.py")
    else:
        dump(REC/"seeds.json",dict(time=time.time_ns(),items=[secrets.randbits(63) for _ in range(N)]))


if __name__=="__main__":
    capture(int(sys.argv[1]),Path(sys.argv[2]))
