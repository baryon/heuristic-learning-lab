"""Import exactly one independent problem and copy only the public packet."""
from pathlib import Path
import secrets
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,TASK,GEN,RECORD,check,keep,load,obj,files,seal,frozen
from evaluate import evaluate,task,visible,source,rows,passes

ASSIGN = ROOT/"assignment.json"
ARMS = ("B","C")


def packet(work,a):
    dst = work/a
    for src in (TASK/"task.json",TASK/"baseline.py",ROOT/"protocol.md",ROOT/"developer.md",ROOT/"trace.py"):
        keep(dst/src.name,src.read_bytes())
    if load(ASSIGN)[a]=="adaptive":
        keep(dst/"SKILL.md",(GEN/"SKILL.md").read_bytes())
    obj(dst/"base.visible.json",visible("base"))


def install(work):
    frozen()
    for name in ("task.json","judge.py","baseline.py","author.md"):
        keep(TASK/name,(work/"author"/name).read_bytes())
    if not ASSIGN.exists():
        flip = secrets.randbelow(2)
        obj(ASSIGN,{k:("adaptive" if i==flip else "code") for i,k in enumerate(ARMS)})
    seal("task",files(TASK)+[ROOT/p for p in ("start.py","trace.py","evaluate.py")]+[ASSIGN])
    print(task().info["id"],load(ASSIGN))
    evaluate("train",["base"])
    check(passes(rows("train","base")),"baseline failure")
    for a in ARMS:
        packet(work,a)


if __name__=="__main__":
    install(Path(sys.argv[1]))
