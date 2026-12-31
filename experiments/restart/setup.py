"""Local sealing and handoff. The evaluation seeds are the last artifact drawn."""
import argparse
import json
import secrets
import sys
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from world import T11, COUNT
BASE = ROOT.parents[1]
DEV = BASE/"runs/stopping"
REC = ROOT/"record"
ROLES = "BC"
RUNTIME = BASE/".agents/skills/learn-observable-task/scripts/worker.py"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, body):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("xb") as f:
        f.write(body)


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(path, data):
    write(path,(json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())


def load(path):
    return json.loads(path.read_bytes())


def lock(name, paths):
    dump(REC/name,dict(time=now(), files={str(p.relative_to(BASE)):digest(p) for p in paths}))


def verify(name):
    obj = load(REC/name)
    for k,h in obj["files"].items():
        check(digest(BASE/k)==h,k)
    return obj["time"]


def old(r):
    return T11/"programs"/(r+".py")


def source(r):
    return ROOT/"programs"/(r+".py")


def initial(r):
    return T11/"record"/f"{r}-auto.csv"


def start():
    files = [ROOT/x for x in ("protocol.md","brief.md","world.py","setup.py")]
    files += [T11/"brief.md", RUNTIME, T11/"world.py"]
    for r in ROLES:
        check(digest(DEV/r/"policy.py")==digest(old(r)), "prior code")
        files.extend([old(r),initial(r),T11/"record"/f"{r}-note.md"])
    lock("lock.json",files)
    for r in ROLES:
        write(DEV/r/"field.md",(ROOT/"brief.md").read_bytes())


def freeze():
    verify("lock.json")
    copies = []
    for r in ROLES:
        folder = DEV/r
        for k,p in [("policy.py",old(r)),("brief.md",T11/"brief.md"),
                    ("note.md",T11/"record"/f"{r}-note.md"), ("field.md",ROOT/"brief.md")]:
            check(digest(folder/k)==digest(p),k)
        py = folder/"monitor.py"
        check(py.stat().st_size <= 12000,"size")
        compile(py.read_bytes(),"<monitor>","exec")
        check((folder/"report.md").read_text().strip(), "report")
        copies.extend([(py,source(r)),(folder/"report.md",REC/f"{r}-report.md")])
    for a,b in copies:
        write(b,a.read_bytes())
    lock("freeze.json",[b for a,b in copies]+[ROOT/"channel.py",ROOT/"run.py"])
    items = [secrets.randbits(96) for _ in range(COUNT)]
    check(len(set(items))==COUNT,"sample")
    dump(REC/"seeds.json",dict(time=now(),items=items))


def seeds():
    data = load(REC/"seeds.json")
    check(verify("lock.json")<verify("freeze.json")<data["time"],"chronology")
    check(len(set(data["items"]))==len(data["items"])==COUNT,"sample")
    return data["items"]


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("start","freeze"))
    args = parser.parse_args()
    (start if args.stage=="start" else freeze)()
