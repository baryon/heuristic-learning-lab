"""Lock the authored programs before designing new T17 mechanisms."""
import sys
import time
import secrets
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE/"record"
sys.path.insert(0,str(HERE))
import legacy
from setup import check,digest,load,dump,ROLES,write
DEPS = ["extension/fixed.py","unlabeled/setup.py","unlabeled/world.py","unlabeled/run.py","unlabeled/record/B/induce.py","fleet/record/B/skill.py","unlabeled/record/C/induce.py","fleet/record/C/skill.py"]
STAGES = (["protocol.md","brief.md","setter.md","legacy.py","capture.py"]+["../"+p for p in DEPS],
          [f"record/{r}/{p}" for r in ROLES for p in ("engine.py","note.md")],
          ["record/setter/setting.py","record/setter/design.md","trial.py"])


def files(i):
    return {p:digest(HERE/p) for p in STAGES[i]}


def verify(i):
    last = 0
    for j in range(i+1):
        meta = load(REC/f"lock{j}.json")
        check(meta["time"]>last and meta["files"]==files(j),("phase",j))
        last = meta["time"]
    return last


def lock(i,workspace):
    if i:
        verify(i-1)
        for p in STAGES[i]:
            if p.startswith("record/"):
                write(HERE/p,(workspace/p[7:]).read_bytes())
    dump(REC/f"lock{i}.json",dict(time=time.time_ns(),files=files(i)))
    if i==2:
        dump(REC/"seeds.json",dict(time=time.time_ns(),items=[secrets.randbits(63) for _ in range(6)]))


if __name__=="__main__":
    lock(int(sys.argv[1]),Path(sys.argv[2]))
