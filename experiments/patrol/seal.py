"""Local timing receipts for the two independent submissions."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
import secrets

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
ROLES = "BC"


def check(ok,k):
    if not ok:
        raise ValueError(k)


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:
        f.write(b)


def dump(p,d):
    write(p,(json.dumps(d,ensure_ascii=False,indent=2)+"\n").encode())


def files(j):
    names = (["protocol.md","brief.md","seal.py","world.py"] if j==0 else
             ["trial.py"]+[f"record/{r}/{n}" for r in ROLES for n in ("note.md","monitor.py")])
    return {p:digest(ROOT/p) for p in names}


def verify(j):
    stamp = 0
    for i in range(j+1):
        d = load(R/f"lock{i}.json")
        check(stamp<d["time"] and d["files"]==files(i),i)
        stamp = d["time"]
    return stamp


def seal(j,work):
    if j:
        verify(0)
        for r in ROLES:
            for n in ("note.md","monitor.py"):
                write(R/r/n,(work/r/n).read_bytes())
    dump(R/f"lock{j}.json",dict(time=time.time_ns(),files=files(j)))
    if j:
        from world import N
        dump(R/"seeds.json",dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(N)]))
    else:
        for r in ROLES:
            (work/r).mkdir()
            shutil.copyfile(ROOT/"brief.md",work/r/"brief.md")


if __name__=="__main__":
    seal(int(sys.argv[1]),Path(sys.argv[2]))
