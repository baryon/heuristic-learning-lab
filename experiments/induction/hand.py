"""Local hand-in only. The evaluation host never executes a developer's helper in its own process."""
from pathlib import Path
import hashlib
import json
import sys
import time


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def listing(folder):
    return {str(p.relative_to(folder)):sha(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc"}


def emit(p,data):
    assert not p.exists(),p
    temp = p.with_suffix(".part")
    temp.write_text(json.dumps(dict(time=time.time_ns(),**data))+"\n")
    temp.rename(p)


def load(p):
    return json.loads(Path(p).read_text())


def main():
    cmd = sys.argv[1]
    if cmd=="start":
        if not Path("start.json").exists():
            emit(Path("start.json"),{})
        print(load("role.json"))
        return
    n = sys.argv[2]
    assert n in ("0","1") and Path("start.json").exists()
    if n=="1":
        assert not load("feedback.json")["stop"]
    d = Path(n)
    plan = d/"plan.md"
    receipt = Path("plan"+n+".json")
    if cmd=="plan":
        assert plan.read_text().strip() and not (d/"policy.py").exists()
        emit(receipt,dict(plan=sha(plan)))
        return
    assert cmd=="done" and load(receipt)["plan"]==sha(plan)
    meta = load(d/"meta.json")
    assert meta["route"] in ("code","model","hybrid")
    assert all(type(meta[k])==int and meta[k]>=0 for k in ("visits","sim_steps"))
    assert meta["notes"] and (meta["cpu_seconds"] is None or meta["cpu_seconds"]>=0)
    for f in ["policy.py"]+([] if meta["route"]=="code" else ["train.py","curve.json","weights.json"]):
        assert (d/f).stat().st_size
    dest = Path("done"+n+".json")
    if not dest.exists():
        emit(dest,dict(files=listing(d)))
    print("Sealed",n,flush=True)
    if n=="0":
        while not Path("feedback.json").exists():
            time.sleep(1)
        response = load("feedback.json")
        print(response["summary"],"stop",response["stop"])


if __name__=="__main__":
    main()
