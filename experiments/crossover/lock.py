"""Revalidate T36 process files and the dated study before importing a problem."""
from pathlib import Path
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SKILLS = REPO/".agents/skills"
GEN = SKILLS/"build-adaptive-rgb"
CORE = SKILLS/"learn-observable-task"
TASK = ROOT/"task"
RECORD = ROOT/"records"


def check(condition,what):
    if not condition:
        raise ValueError(what)


def files(directory):
    return sorted(f for f in directory.rglob("*") if f.is_file() and "__pycache__" not in f.parts)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def load(f):
    return json.loads(f.read_text())


def keep(f,data):
    f.parent.mkdir(parents=True,exist_ok=True)
    if not f.exists():
        f.write_bytes(data)
    check(f.read_bytes()==data,str(f))


def obj(f,data):
    keep(f,(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n").encode())


def seal(name,paths=None):
    p = ROOT/"receipts"/(name+".json")
    if paths is not None:
        hashes = {str(f.relative_to(REPO)):sha(f) for f in paths}
        if not p.exists():
            obj(p,dict(time=time.time_ns(),files=hashes))
        check(load(p)["files"]==hashes,name)
    doc = load(p)
    for path,digest in doc["files"].items():
        check(sha(REPO/path)==digest,path)
    return doc["time"]


def frozen():
    return seal("origin",files(GEN)+files(CORE)+[ROOT/p for p in
                ("protocol.md","author-brief.md","developer.md","lock.py","regression/check.sh")]+
                [ROOT.parent/"adaptive/metrics.py",REPO/"prompts/Codex_Adaptive_Skill.md"])


if __name__=="__main__":
    print(frozen())
