"""Seal the shared brief before release, both policies before the first draw."""
from pathlib import Path
import secrets
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PRIOR = ROOT.parent/"makeup"
sys.path.insert(0,str(PRIOR))
import repair
from repair import check,load,dump,digest,write,ROLES


def files(stage):
    names = (["protocol.md","brief.md","seal_drift.py","factory.py"] if stage==0 else
             ["trial_drift.py"]+[f"record/{r}/{n}" for r in ROLES for n in ("note.md","policy.py")])
    out = {p:digest(ROOT/p) for p in names}
    if stage==0:
        out["makeup"] = digest(PRIOR/"archive.json")
    return out


def verify(stage):
    stamp = 0
    for j in range(stage+1):
        item = load(R/f"lock{j}.json")
        check(stamp<item["time"] and item["files"]==files(j),j)
        stamp = item["time"]
    return stamp


def history():
    prev = repair.inputs()
    check(all(digest(PRIOR/n)==v for n,v in load(PRIOR/"archive.json").items()),"T26")
    return set(prev["prior"]+prev["fresh"]+repair.prior_seeds()+repair.seeds())


def seal(stage,work):
    if stage:
        verify(0)
        history()
        for r in ROLES:
            for n in ("note.md","policy.py"):
                write(R/r/n,(work/r/n).read_bytes())
    dump(R/f"lock{stage}.json",dict(time=time.time_ns(),files=files(stage)))
    if stage:
        verify(1)
        dump(R/"seeds.json",dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(factory.N)]))
    else:
        for r in ROLES:
            (work/r).mkdir()
            shutil.copyfile(ROOT/"brief.md",work/r/"brief.md")


if __name__=="__main__":
    sys.path.insert(0,str(ROOT))
    import factory
    seal(int(sys.argv[1]),Path(sys.argv[2]))
