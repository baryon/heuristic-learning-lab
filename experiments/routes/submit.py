"""Scratch side of a one-way hand-in. The host snapshots each immutable submission."""
import hashlib
import json
from pathlib import Path
import sys
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashes(root):
    return {str(p.relative_to(root)):digest(p) for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc"}


def emit(path,data):
    p = Path(path)
    data["time"] = time.time_ns()
    assert not p.exists()
    p.with_suffix(".part").write_text(json.dumps(data))
    p.with_suffix(".part").rename(p)


def main():
    role = json.loads(Path("role.json").read_text())
    op = sys.argv[1]
    if op=="start":
        if not Path("start.json").exists():
            emit("start.json",{})
        print(role)
        return
    n = int(sys.argv[2])
    home = Path(str(n))
    assert Path("start.json").exists()
    assert (n==0 if role["stage"]=="first" else 1<=n<=3)
    parent = None
    if n>0:
        d = json.loads(Path(f"feedback{n-1}.json").read_text())
        assert not d["stop"]
        parent = d["parent"]
    plan = home/"plan.md"
    seal = Path(f"plan{n}.json")
    assert plan.read_text().strip()
    if op=="plan":
        assert not (home/"policy.py").exists()
        emit(seal,dict(plan=digest(plan),parent=parent))
        return
    assert op=="done"
    assert json.loads(seal.read_text())["plan"]==digest(plan)
    m = json.loads((home/"meta.json").read_text())
    assert m["parent"]==parent and type(m["parent"])==type(parent)
    assert m["route"] in (["code"] if role["route"]=="code" else ["code","model","hybrid"])
    for k in ("sim_steps","visits"):
        assert type(m[k])==int and m[k]>=0
    assert m["notes"] and (m["cpu_seconds"] is None or m["cpu_seconds"]>=0)
    for file in ["policy.py"]+([] if m["route"]=="code" else ["ablate.py","train.py","weights.json","curve.json"]):
        assert (home/file).stat().st_size
    dest = Path(f"done{n}.json")
    if not dest.exists():
        emit(dest,dict(hashes=hashes(home)))
    print("Sealed",n,flush=True)
    if n:
        answer = Path(f"feedback{n}.json")
        while not answer.exists():
            time.sleep(1)
        print(answer.read_text())


if __name__=="__main__":
    main()
