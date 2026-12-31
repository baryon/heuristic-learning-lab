"""T5 paired evaluation. Programs receive only the observations in public.md."""
import argparse
import csv
import hashlib
import io
import json
import secrets
import select
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import world

REC = ROOT/"record"
DEV = ROOT.parents[1]/"runs/timing"
ROLES = {"B":"ash","C":"elm"}
COLS = ("pair","side","mode","moves","requests","probes","alarms","status")
RUNTIME = ROOT.parents[1]/".agents/skills/learn-observable-task/scripts/worker.py"


def check(value, name):
    if not value:
        raise ValueError(name)


def load(p):
    return json.loads(p.read_bytes())


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, data):
    with p.open("xb") as f:
        f.write(data)


def dump(p, data):
    write(p, (json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())


def source(tag):
    return ROOT/"programs"/f"{tag}.py"


def path(tag,kind,dense):
    return REC / f"{tag}-{'full' if dense else 'sparse'}-{kind}.csv"


def check_start():
    start = load(REC/"start.json")
    for p,h in start["files"].items():
        check(digest(ROOT/p)==h,p)
    return start["time"]


def freeze():
    check_start()
    entries = {"supplement.md":dict(hash=digest(ROOT/"supplement.md"))}
    for tag,who in ROLES.items():
        folder = DEV/who
        check(digest(folder/"public.md")==digest(ROOT/"public.md"),"brief changed")
        py = folder/"policy.py"
        compile(py.read_bytes(),"<candidate>","exec")
        check(py.stat().st_size<=9000,"size")
        for start,dest in [(py,source(tag)),(folder/"note.md",REC/f"{tag}.md")]:
            write(dest,start.read_bytes())
            entries[str(dest.relative_to(ROOT))] = dict(hash=digest(dest),
                                                      mtime_ns=start.stat().st_mtime_ns)
    dump(REC/"freeze.json",dict(time=now(),files=entries))
    seeds = [secrets.randbits(96) for _ in range(2*world.PAIRS)]
    check(len(set(seeds))==len(seeds),"repeated source")
    dump(REC/"seeds.json",dict(time=now(),items=seeds))


def locked():
    first = check_start()
    freeze = load(REC/"freeze.json")
    seeds = load(REC/"seeds.json")
    check(first<freeze["time"]<=seeds["time"],"out of order")
    for name,meta in freeze["files"].items():
        check(digest(ROOT/name)==meta["hash"],name)
    items = seeds["items"]
    check(len(items)==len(set(items))==2*world.PAIRS,"sample size")
    return items


def times(probes):
    return tuple(int(v.split(":")[0]) for v in probes.split())


def response(p, n):
    if not select.select([p.stdout],[],[],2)[0]:
        raise TimeoutError()
    row = p.stdout.readline()
    check(len(row)==n+1 and row[-1:]==b"\n","bad worker")
    return row[:-1].decode("ascii")


class Stream:
    def __init__(self,tag):
        self.tag, self.p = tag,None

    def close(self):
        p = self.p
        if p:
            p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()
            self.p = None

    def run(self,seed,kind,dense,plan=None):
        moves, requests, probes, alarms = "", [], [], []
        status = "ok"
        try:
            if self.p is None:
                self.p = subprocess.Popen(
                    [sys.executable,"-ISB",str(ROOT/"worker.py"),str(source(self.tag))],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
                check(select.select([self.p.stdout],[],[],5)[0] and
                      self.p.stdout.readline() in (b"seccomp\n",b"audit\n"), "worker startup")
            p = self.p
            p.stdin.write(b"!1" if dense else b"!0")
            for t,(x,y,seen,state) in enumerate(world.inputs(seed,kind,dense),1):
                left = world.LIMIT - len(probes)
                p.stdin.write(bytes(48+v for v in x)+bytes((t,left)))
                row = response(p,6)
                action,ask,z = row[0],row[1]=="1",row[2:]
                if ask:
                    requests.append(str(t))
                use = ask if plan is None else t in plan
                if use:
                    check(left>0,"budget")
                    v = world.outlet(tuple(map(int,z)),state)
                    probes.append(f"{t}:{z}{v}")
                else:
                    v = y if seen else 4
                p.stdin.write(bytes((int(use),v)))
                alarm = response(p,1)
                moves += action
                if alarm=="1":
                    alarms.append(str(t))
        except (OSError,ValueError,TimeoutError) as exc:
            status = type(exc).__name__
            self.close()
        return dict(moves=moves,requests=" ".join(requests),probes=" ".join(probes),
                    alarms=" ".join(alarms),status=status)


def campaign(tag,kind,dense,seeds,create):
    target = path(tag,kind,dense)
    pipe = Stream(tag)
    output = io.StringIO()
    writer = csv.DictWriter(output,fieldnames=COLS,lineterminator="\n")
    writer.writeheader()
    errors = 0
    try:
        for block in range(world.PAIRS):
            schedules = {}
            for mode in world.MODES:
                for side in (0,1):
                    schedule = {"fixed":(32,64),"none":(),"auto":None}.get(mode)
                    if mode=="yoked":
                        schedule = schedules[1-side]
                    row = pipe.run(seeds[2*block+side],kind,dense,schedule)
                    if mode=="auto":
                        schedules[side] = times(row["probes"])
                    errors += int(row["status"]!="ok")
                    writer.writerow(dict(pair=block,side=side,mode=mode,**row))
    finally:
        pipe.close()
    data = output.getvalue().encode()
    if create:
        write(target,data)
    check(target.read_bytes()==data,str(target))
    print(target.name,world.PAIRS*8,"streams",errors,"errors",flush=True)


def tasks():
    return [(tag,kind,dense) for tag in ROLES for kind in world.KINDS for dense in (True,False)]


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--create",action="store_true",help="first collection only")
    cli.add_argument("--jobs",type=int,default=8)
    a = cli.parse_args()
    if a.create:
        freeze()
    items = locked()
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        jobs = [pool.submit(campaign,*key,items,a.create) for key in tasks()]
        for job in jobs:
            job.result()
    locked()
