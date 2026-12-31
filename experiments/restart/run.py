"""T12 continual assessment. The monitor sees neither test orders nor their scores."""
import argparse
import csv
import io
import select
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import ROOT, REC, ROLES, check, source, old, initial, write, seeds
from world import KINDS, MODES, BANDS, DAYS, BUDGET, config, days, read


@lru_cache(None)
def tree(role):
    # Look up the T11 author's next action by past observations alone.
    actions = {}
    with initial(role).open(newline="") as f:
        for row in csv.DictReader(f):
            tape,slots = row["tape"],row["slots"]
            for j,x in enumerate(tape):
                check(actions.setdefault(slots[:j],x)==x, "invalid calibration prefix")
            check(actions.setdefault(slots,row["decision"])==row["decision"],"invalid stop")
    return actions


class Worker:
    def __init__(self,role):
        self.role = role
        self.child = None

    def receive(self,seconds):
        p = self.child
        if not select.select([p.stdout],[],[],seconds)[0]:
            raise TimeoutError()
        data = p.stdout.readline()
        check(data.endswith(b"\n"),"worker ended")
        return data.decode("ascii").strip()

    def call(self,question):
        self.child.stdin.write((question+"\n").encode())
        answer = self.receive(4)
        check(answer!="!", "bad answer")
        return answer

    def reset(self,code):
        if not self.child:
            self.child = subprocess.Popen(
                [sys.executable,"-ISB",str(ROOT/"channel.py"),str(old(self.role)),str(source(self.role))],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
            check(self.receive(8)=="ready","startup")
        check(self.call("!"+code)=="ok","initialization")

    def close(self):
        if self.child:
            p = self.child
            p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()
            self.child = None


def episode(worker,seed,kind,band,mode):
    current = config(seed)[0]
    left = 0 if mode=="passive" else BUDGET
    tests, answers, decisions = [""]*DAYS, [""]*DAYS, []
    status = "ok"
    try:
        if mode in ("auto","passive"):
            worker.reset(current)
        for t,(code,tape,slots,_) in enumerate(days(seed,kind,band)):
            triggered = mode=="trigger" and read(tape,current)!=slots
            while True:
                a,b = tests[t], answers[t]
                if mode=="hold" or (mode=="trigger" and not triggered):
                    action = current
                elif mode=="trigger":
                    action = tree(worker.role)[b]
                    if action=="-" or (len(action)==1 and left==0):
                        action = current
                else:
                    action = worker.call(f"{t+1}/{tape}/{slots}/{a}/{b}/{left}")
                if len(action)==10:
                    current = action
                    decisions.append(action)
                    break
                check(len(action)==1 and action in "01234" and left>0 and len(a)<16, "budget")
                tests[t] += action
                answers[t] += read(tests[t],code)[-1]
                left -= 1
    except (OSError, ValueError, TimeoutError) as error:
        status = type(error).__name__
        worker.close()
    return dict(decisions="".join(decisions), tests="/".join(tests),
                answers="/".join(answers), status=status)


def batch(role,kind,band,items,start):
    worker = Worker(role)
    try:
        return [dict(i=start+i,mode=m,**episode(worker,seed,kind,band,m))
                for i,seed in enumerate(items) for m in MODES]
    finally:
        worker.close()


def path(role,kind,band):
    return REC/f"{role}-{band}-{kind}.csv"


def run(create,jobs):
    items = seeds()
    for role in ROLES:
        tree(role)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = {(r,k,b):[] for r in ROLES for k in KINDS for b in BANDS}
        for start in range(0,len(items),16):
            for key,group in tasks.items():
                group.append(pool.submit(batch,*key,items[start:start+16],start))
        for key,group in tasks.items():
            rows = [row for future in group for row in future.result()]
            buf = io.StringIO()
            writer = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            data = buf.getvalue().encode()
            p = path(*key)
            if create:
                write(p,data)
            check(p.read_bytes()==data,p)
            print(*key,len(rows),sum(row["status"]!="ok" for row in rows),"errors",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["collect","rerun"],default="rerun",nargs="?")
    parser.add_argument("--jobs",type=int,default=8)
    args = parser.parse_args()
    run(args.stage=="collect",args.jobs)
