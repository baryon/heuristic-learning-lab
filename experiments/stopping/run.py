"""T11. Walk the actual observation tree over the full cabinet population."""
import argparse
import csv
import io
import json
import select
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from world import START, PAIRS, put

BASE = ROOT.parents[1]
DEV = BASE/"runs/stopping"
REC = ROOT/"record"
ROLES = "BC"
MODES = ("auto","fixed","prior")
T9 = ROOT.parent/"cabinet/record"
RUNTIME = BASE/".agents/skills/learn-observable-task/scripts/worker.py"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, buf):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("xb") as stream:
        stream.write(buf)


def load(path):
    return json.loads(path.read_bytes())


def dump(path, obj):
    write(path,(json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode())


def lock(path, files):
    dump(path,dict(time=now(), files={str(p.relative_to(BASE)):digest(p) for p in files}))


def verify(path):
    obj = load(path)
    for k,h in obj["files"].items():
        check(digest(BASE/k)==h,k)
    return obj["time"]


def plan(role):
    return T9/f"{role}-plan1.json"


def source(role):
    return ROOT/"programs"/(role+".py")


def start():
    lock(REC/"lock.json",[ROOT/k for k in ("protocol.md","brief.md","world.py","channel.py","run.py")]
         + [plan(r) for r in ROLES] + [RUNTIME])
    for r in ROLES:
        write(DEV/r/"brief.md",(ROOT/"brief.md").read_bytes())


def freeze():
    verify(REC/"lock.json")
    copies = []
    for r in ROLES:
        folder = DEV/r
        check(digest(folder/"brief.md")==digest(ROOT/"brief.md"),"brief")
        py = folder/"policy.py"
        check(py.stat().st_size<=12000, "oversize")
        compile(py.read_bytes(), "<submission>", "exec")
        check((folder/"note.md").read_text().strip(), "note")
        copies.extend([(py,source(r)),(folder/"note.md",REC/f"{r}-note.md")])
    for a,b in copies:
        write(b,a.read_bytes())
    lock(REC/"freeze.json",[p for _,p in copies])


def locked():
    check(verify(REC/"lock.json")<verify(REC/"freeze.json"),"chronology")


class Worker:
    def __init__(self,role):
        self.role = role
        self.child = None
        self.fixed = self.launch()

    def launch(self):
        self.child = subprocess.Popen([sys.executable,"-ISB",str(ROOT/"channel.py"),str(source(self.role))],
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        fixed = self.read(8)
        check(len(fixed)==16 and set(fixed)<=set(START),"worker setup")
        return fixed

    def read(self,seconds):
        p = self.child
        if not select.select([p.stdout],[],[],seconds)[0]:
            raise TimeoutError()
        result = p.stdout.readline()
        check(result.endswith(b"\n"),"worker output")
        return result[:-1].decode("ascii")

    def choose(self,tape,slots):
        try:
            if self.child is None:
                check(self.launch()==self.fixed,"inconsistent fixed")
            self.child.stdin.write(f"{tape}/{slots}\n".encode())
            return self.read(4)
        except (OSError,ValueError,TimeoutError):
            self.close()
            return "!"

    def close(self):
        if self.child:
            p = self.child
            p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()
            self.child = None


def walk(choose=None, fixed=None):
    rows = [None]*len(PAIRS)
    def visit(tape,slots,group):
        if fixed is not None:
            if len(group)==1:
                action = PAIRS[group[0][0]]
            elif len(tape)==16:
                action = "-"
            else:
                action = fixed[len(tape)]
        else:
            action = choose(tape,slots)
        if len(action)!=1 or action not in START:
            for i,_ in group:
                rows[i] = dict(i=i,tape=tape,slots=slots,decision=action)
            return
        check(len(tape)<16,"budget")
        children = {}
        for i,order in group:
            if len(tape)==8:
                order = START
            j = order.index(action)
            children.setdefault(j,[]).append((i,put(order,j,PAIRS[i])))
        for j,states in sorted(children.items()):
            visit(tape+action,slots+str(j),states)
    visit("","",list(enumerate([START]*len(PAIRS))))
    return rows


def csv_bytes(rows):
    buf = io.StringIO()
    out = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    return buf.getvalue().encode()


def run(role,create):
    p = Worker(role)
    def record(name,body):
        path = REC/f"{role}-{name}"
        if create:
            write(path,body)
        check(path.read_bytes()==body,path)
    try:
        record("fixed.txt",(p.fixed+"\n").encode())
        prior = "".join(q["tape"] for q in load(plan(role))["queries"])
        for mode in MODES:
            rows = walk(p.choose) if mode=="auto" else walk(fixed=p.fixed if mode=="fixed" else prior)
            record(mode+".csv",csv_bytes(rows))
            print(role,mode,len(rows),sum(r["decision"]=="!" for r in rows),"errors",flush=True)
    finally:
        p.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["start","collect","rerun"],default="rerun",nargs="?")
    arg = parser.parse_args().stage
    if arg=="start":
        start()
    else:
        if arg=="collect":
            freeze()
        locked()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda role:run(role,arg=="collect"),ROLES))
