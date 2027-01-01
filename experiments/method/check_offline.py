"""Install each product separately and compare its actions to the selected source."""
import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import (ROOT,TASKS,ARMS,STUDIES,Study,load,episode,sha,require,
                       package,load_task,task_files,check_package,keep,obj,locked)
BLIND = ROOT.parent/"blind"
sys.path.insert(0,str(BLIND))
from offline import parse_trace,playback
from scan import scan


def samples(s,i):
    used = s.used | {load(ROOT/"receipts"/f"task-{i}.json")["example"]}
    seeds = s.seeds | {0}
    for v in ("standard","stress"):
        start = 31000000+100000*int(i)+(10000 if v=="stress" else 0)
        for j in range(100):
            batch = list(range(start,start+10))
            cases = {s.judge().make(k,v).case_id for k in batch}
            if len(cases)==10 and not cases & used and not seeds.intersection(batch):
                break
            start += 10
        else:
            raise ValueError("no distinct batch")
        seeds.update(batch)
        used.update(cases)
        yield v,start


def inspect(s,source,policy,folder,v,start):
    batch = load(folder/"episodes.json")
    text = (folder/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,replays = json.JSONDecoder().raw_decode(text)[0]
    require(batch["variant"]==v and info==s.judge().info,"task")
    require(sha(source)==sha(policy)==batch["policy"],"wrong source")
    require(len(replays)==10,"batch")
    results = []
    for j,(row,frameset) in enumerate(zip(batch["results"],replays,strict=True)):
        require(len(frameset)==1,"package count")
        result,frames = next(iter(frameset.values()))
        original = []
        expected,_ = episode(s.judge(),source,start+j,v,original)
        require(row.pop("latency_us") and row==expected==result and frames==original,"different from source")
        require(result["mode"]=="seccomp" and result["status"] in ("won","lost"),"runtime")
        images = [base64.b64decode(x[0],validate=True) for x in frames]
        require(playback(policy,images)==[x[1:] for x in frames],"RGB playback mismatch")
        results.append(result)
    return dict(start=start,actions=sum(r["steps"] for r in results),
                wins=sum(r["status"]=="won" for r in results),score=sum(r["score"] for r in results))


def install(s,g,v,start,record):
    skill = package(g)
    manifest = check_package(skill)
    require(manifest["task"]==task_files(TASKS/g[0]),"contract")
    source = s.policy(load(s.root/"freeze.json")["selected"])
    archive = ROOT/"offline"/g/v
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        work = base/"clean"
        dst = work/".agents"/"skills"/skill.name
        shutil.copytree(skill,dst)
        (work/"task").mkdir()
        for name in manifest["task"]:
            shutil.copyfile(TASKS/g[0]/name,work/"task"/name)
        args = [str((dst/"scripts/run.py").relative_to(work)),"--task","task",
                "--episodes","10","--seed",str(start),"--out","batch"]
        if v=="stress":
            args.append("--stress")
        cmd = ["/usr/bin/strace","-ff","-s","250","-e","trace=network,execve,openat",
               "-o",str(base/"trace"),sys.executable,"-ISB",str(BLIND/"guard.py"),*args]
        t = time.monotonic()
        res = subprocess.run(cmd,env={},cwd=work,stdin=subprocess.DEVNULL,
                             capture_output=True,text=True,timeout=360)
        duration = time.monotonic()-t
        require(res.returncode==0,(res.stdout,res.stderr))
        guard = json.loads(res.stdout.splitlines()[0])
        require(guard["env"]==0 and guard["script_unreadable"]==13,"guards")
        logs = list(base.glob("trace.*"))
        for log in logs:
            text = log.read_text()
            require(str(ROOT) not in text and "/studies/" not in text and "/records/" not in text,"access")
        tree = parse_trace(logs)
        data = inspect(s,source,dst/"scripts/policy.py",work/"batch",v,start)
        print(g,v,data,flush=True)
        if record and not (archive/"result.json").exists():
            for name in ("episodes.json","replay.html"):
                keep(archive/name,(work/"batch"/name).read_bytes())
            obj(archive/"result.json",dict(**data,guard=guard,processes=tree,seconds=duration,argv=args))
        saved = load(archive/"result.json")
        require(all(saved[k]==x for k,x in data.items()),"archived batch")
        require(inspect(s,source,skill/"scripts/policy.py",archive,v,start)==data,"archived observations")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--host",action="store_true")
    cli.add_argument("--record",action="store_true")
    args = cli.parse_args()
    locked()
    require((ROOT/"receipts/selection.json").exists(),"selection required")
    for g in ARMS:
        s = Study(STUDIES/g)
        for v,start in samples(s,g[0]):
            install(s,g,v,start,args.record)
        if args.host:
            status = scan(package(g))
            require(status["enabled"],"disabled")
            if args.record:
                obj(ROOT/"offline"/g/"host.json",status)
            print(g,status,flush=True)
