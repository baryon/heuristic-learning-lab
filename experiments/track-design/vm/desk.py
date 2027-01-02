"""A single external role. Every call starts a new VM with that role's files only."""
from pathlib import Path
import fcntl
import json
import sys
import time

base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from machine import boot


def submit():
    lab=Path((base/"runtime").read_text().strip())
    req=sys.stdin.buffer.read(50000).decode()
    with open(base/"runtime","r") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        n=len(list(base.glob("call-*.json")))
        if n>=12 or (base/"closed").exists():
            raise SystemExit("closed")
        if n and time.time()-json.loads((base/"call-00.json").read_text())["start"]>1200:
            raise SystemExit("time limit")
        prev=base/f"call-{n-1:02d}.json"
        data=json.loads(prev.read_text())["files"] if n else {"brief":(base/"brief").read_text()}
        start=time.time()
        log=base/f"call-{n:02d}.json"
        log.write_text(json.dumps(dict(start=start,code=req,files=data),ensure_ascii=False))
        try:
            x=boot(lab,data,req)
            if x["files"].get("brief")!=data["brief"]: raise ValueError("brief")
            if not set(x["files"])<={"brief","contract.md","family.py","notes.md","draft.py"}:
                raise ValueError("file name")
        except Exception as e:
            x=dict(files=data,log="VM failed "+type(e).__name__)
        log.write_text(json.dumps(dict(start=start,code=req,end=time.time(),**x),ensure_ascii=False))
        print(x["log"])
        print("calls left",11-n)
        if x["log"].strip()=="SEAL":
            (base/"closed").touch()


if __name__=="__main__":
    submit()
