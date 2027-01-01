"""Host-side sampling and paired episodes. Only the worker receives pixels."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from functools import lru_cache
import csv
import hashlib
import json
import os
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent
REPO = LAB.parent
METHOD = LAB/"method"
TASK = METHOD/"tasks/1"
BASE = METHOD/"exports/1G0/play-delta-water-pacts"
sys.path.insert(0,str(BASE/"scripts"))
import run as runner

G0 = BASE/"scripts/policy.py"
sha,load = runner.sha,runner.load
SIZES = {"train":(80,20),"valid":(80,20),"blind":(300,300),"offline":(10,10),
         **{"confirm"+str(i):(30,0) for i in range(1,7)}}


def check(value,why):
    if not value:
        raise ValueError(why)


def files(d):
    return sorted(p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    check(not p.exists(),p)
    tmp = p.with_suffix(p.suffix+".part")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n")
    tmp.replace(p)


def receipt(name,paths=None):
    dest = ROOT/"receipts"/(name+".json")
    if paths is not None and not dest.exists():
        save(dest,dict(time=time.time_ns(),files={str(f.relative_to(REPO)):sha(f) for f in paths}))
    doc = load(dest)
    for f,h in doc["files"].items():
        check(sha(REPO/f)==h,"modified "+f)
    return doc["time"]


def start():
    check(runner.check_package(BASE)["task"]==runner.task_files(TASK),"baseline")
    receipt("start",files(BASE)+[TASK/k for k in ("task.json","judge.py")]+
            [ROOT/k for k in ("protocol.md","host.py","visible.py")])
    print("locked",sha(G0))


@lru_cache(None)
def task():
    return runner.load_task(TASK)


def previous():
    sys.path.insert(0,str(LAB/"forecast"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("previous_trials",LAB/"forecast/host.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    old_cases = mod.old_cases
    seeds,seen = old_cases("1",task())
    paths = [METHOD/"studies/1G1/cases"]
    paths += [LAB/k/"cases/1" for k in ("forecast","review","challenge","strata")]
    for d in paths:
        check(d.is_dir(),d)
        for p in d.glob("*.json"):
            for seed,case in load(p)["pairs"]:
                seeds.add(seed)
                seen.add(case)
    for mode in ("standard","stress"):
        for r in load(METHOD/"offline/1G1"/mode/"episodes.json")["results"]:
            seeds.add(r["seed"])
            seen.add(r["case"])
    with (REPO/"docs/audits/T30-T35/T31-water-diagnosis.csv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            seed = int(row["seed_text"][1:])
            seeds.add(seed)
            seen.add(task().make(seed,row["variant"]).case_id)
    return seeds,seen


def casefile(group):
    return ROOT/"cases"/(group+".json")


def cases(group):
    return load(casefile(group))["games"]


def draw(group=None):
    receipt("start")
    seeds,seen = previous()
    paths = sorted((ROOT/"cases").glob("*.json"))
    for p in paths:
        key = p.stem
        receipt("cases-"+key)
        games = cases(key)
        check([v for v,s,c in games]==modes(key),"split size")
        for v,s,c in games:
            check(s not in seeds and c not in seen and task().make(s,v).case_id==c,"case")
            seeds.add(s)
            seen.add(c)
    if group is None or casefile(group).exists():
        return
    if group=="valid":
        receipt("shortlist")
    if group in ("blind","offline"):
        receipt("freeze" if group=="blind" else "delivery")
    if group.startswith("confirm"):
        receipt("v"+group[7:])
    games = []
    for v in modes(group):
        for _ in range(100):
            s = games[-1][1]+1 if group=="offline" and games and games[-1][0]==v else secrets.randbits(63)
            c = task().make(s,v).case_id
            if s not in seeds and c not in seen:
                break
            check(group!="offline","batch overlap")
        else:
            raise RuntimeError("case exhaustion")
        seeds.add(s)
        seen.add(c)
        games.append([v,s,c])
    save(casefile(group),dict(time=time.time_ns(),games=games))
    receipt("cases-"+group,[casefile(group)])


def modes(key):
    a,b = SIZES[key]
    return ["stress"]*a+["standard"]*b


def policy(name):
    return G0 if name=="g0" else ROOT/name/"policy.py"


def output(group,name):
    return ROOT/"runs"/group/(name+".json")


class TimedWorker(runner.Worker):
    def __init__(self,*args):
        self.begin = time.perf_counter_ns()
        super().__init__(*args)

    def receive(self):
        result = super().receive()
        if not hasattr(self,"cold"):
            self.cold = (time.perf_counter_ns()-self.begin)//1000
        return result

    def close(self):
        global resources
        info = Path(f"/proc/{self.process.pid}/status")
        peak = 0
        try:
            for line in info.read_text().splitlines():
                if line.startswith("VmHWM:"):
                    peak = int(line.split()[1])
        except OSError:
            pass
        resources = [getattr(self,"cold",0),peak]
        super().close()


def play(job):
    import base64
    from visible import decode
    name,game,record = job
    variant,seed,case = game
    runner.Worker = TimedWorker
    frames = []
    t = time.monotonic()
    r,us = runner.episode(task(),policy(name),seed,variant,frames)
    duration = time.monotonic()-t
    check(r.pop("case")==case and r.pop("seed")==seed,"opening")
    r["actions"] = [f[1] for f in frames if f[0]]
    if record:
        r["visible"] = [decode(base64.b64decode(f[0])) for f in frames if f[0]]
    r.update(variant=variant,us=us,cold_us=resources[0],peak_kib=resources[1],seconds=duration)
    return r


def rows(group,name):
    f = load(output(group,name))
    check(f["source"]==sha(policy(name)) and f["cases"]==sha(casefile(group)),"source")
    return f["data"]


def outcome(data):
    return [sum(r["status"]=="won" for r in data),sum(r["score"] for r in data)]


def brief(data):
    return {mode:outcome([r for r in data if r["variant"]==mode]) for mode in ("stress","standard")}


def run(group,names,verify=False):
    draw(group if not verify else None)
    for name in names:
        if name!="g0":
            receipt(name)
        path = output(group,name)
        if path.exists() and not verify:
            receipt(group+"-"+name)
            continue
        begin = time.time_ns()
        jobs = [(name,game,group=="train") for game in cases(group)]
        with ProcessPoolExecutor(max_workers=16) as pool:
            records = list(pool.map(play,jobs))
        if verify:
            for a,b in zip(rows(group,name),records,strict=True):
                for key in ("status","score","actions","steps","trace","variant","visible","mode"):
                    check(a.get(key)==b.get(key),(group,name,key))
        else:
            save(path,dict(time=begin,source=sha(policy(name)),cases=sha(casefile(group)),data=records))
            receipt(group+"-"+name,[path])
        if group=="train" or verify:
            print(group,name,brief(records),flush=True)


if __name__=="__main__":
    start()
    run("train",["g0"])
