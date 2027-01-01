"""Export both frozen versions with the T36 builder and verify isolated execution."""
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
from lock import ROOT,REPO,TASK,GEN,SKILLS,check,files,sha,obj,seal,load
from evaluate import cases,task,source,runner,draw
from start import ARMS,ASSIGN
from select_versions import DELIVERY,route

BLIND = ROOT.parent/"blind"
sys.path.insert(0,str(BLIND))
from scan import scan
from offline import parse_trace,playback

ARCH = ROOT/"offline"
ID = "play-twin-halls"


def package(a):
    return (SKILLS if load(ASSIGN)[a]=="adaptive" else ROOT/"control")/ID


def export(a,record):
    pack = package(a)
    name = load(DELIVERY)[a]
    kind = route(name)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/pack.name
        cmd = [sys.executable,"-ISB",GEN/"scripts/bundle.py","--task",TASK.relative_to(REPO),
               "--policy",source(name),"--expected",sha(source(name)),"--version",name,
               "--route",kind,"--out",out]
        if kind!="code":
            cmd += ["--weights","COEFFICIENTS"]
        subprocess.run(cmd,cwd=REPO,check=True)
        if record and not pack.exists():
            shutil.copytree(out,pack)
        checksum = lambda d:{str(p.relative_to(d)):sha(p) for p in files(d)}
        check(checksum(pack)==checksum(out) and sha(source(name))==sha(pack/"scripts/policy.py"),"export")
        subprocess.run([sys.executable,"-ISB",out/"scripts/check.py"],check=True)


def inspect(a,d,variant,reproduce):
    name = load(DELIVERY)[a]
    PACK = package(a)
    data = load(d/"episodes.json")
    text = (d/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,series = json.JSONDecoder().raw_decode(text)[0]
    check(task().info==info and data["variant"]==variant,"task")
    check(data["policy"]==sha(source(name)),"pre-export bytes")
    batch = [g for g in cases("offline") if g[0]==variant]
    check(len(batch)==len(series)==len(data["results"])==10,"ten games")
    records = []
    for (_,seed,case),result,view in zip(batch,data["results"],series,strict=True):
        check(set(view)=={name},"single version")
        expected,frames = view[name]
        check(result.pop("latency_us") and result==expected,"archived replay")
        check(result["seed"]==seed and result["case"]==case,"opening")
        check(result["mode"]=="seccomp" and result["status"] in ("won","lost"),"filtered")
        check(len(frames)==result["steps"]<=16 and len(frames)>0,"steps")
        if reproduce:
            trace = []
            original,_ = runner.episode(task(),source(name),seed,variant,trace)
            check(original==result and trace==frames,"export differs from selected policy")
            rgb = [base64.b64decode(f[0],validate=True) for f in frames]
            check(playback(PACK/"scripts/policy.py",rgb)==[f[1:] for f in frames],"RGB replay")
        records.append(dict(actions=[f[1] for f in frames],score=result["score"],trace=result["trace"],
                            won=result["status"]=="won"))
    return records


def install(a,mode,record):
    PACK = package(a)
    directory = ARCH/a/mode
    seed = next(s for v,s,c in cases("offline") if v==mode)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        work = base/"clean"
        skill = work/".agents/skills"/PACK.name
        shutil.copytree(PACK,skill)
        (work/"task").mkdir()
        for p in ("task.json","judge.py"):
            shutil.copyfile(TASK/p,work/"task"/p)
        args = [str((skill/"scripts/run.py").relative_to(work)),"--task","task","--episodes","10",
                "--seed",str(seed),"--out","batch"]
        if mode=="stress":
            args.append("--stress")
        cmd = ["/usr/bin/strace","-ff","-s","250","-e","trace=network,execve,openat",
               "-o",str(base/"trace"),sys.executable,"-ISB",BLIND/"guard.py",*args]
        start = time.monotonic()
        run = subprocess.run(cmd,cwd=work,stdin=subprocess.DEVNULL,text=True,
                             capture_output=True,timeout=120,env={})
        duration = time.monotonic()-start
        check(run.returncode==0,(run.stdout,run.stderr))
        guard = json.loads(run.stdout.splitlines()[0])
        check(guard["env"]==0 and guard["script_unreadable"]==13,"guard")
        logs = list(base.glob("trace.*"))
        check(all(str(ROOT) not in log.read_text() for log in logs),"research directory access")
        tree = parse_trace(logs)
        data = inspect(a,work/"batch",mode,True)
        if record and not directory.exists():
            directory.mkdir(parents=True,exist_ok=False)
            for name in ("episodes.json","replay.html"):
                shutil.copyfile(work/"batch"/name,directory/name)
            obj(directory/"evidence.json",dict(argv=args,guard=guard,processes=tree,seconds=duration,records=data))
        evidence = load(directory/"evidence.json")
        check(inspect(a,directory,mode,False)==data==evidence["records"],"archived batch differs")
        print(a,mode,"wins",sum(x["won"] for x in data),"matched steps",sum(len(x["actions"]) for x in data))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--scan",action="store_true")
    args = parser.parse_args()
    seal("delivery")
    for a in ARMS:
        export(a,args.record)
    if args.record:
        seal("packages",files(package("B"))+files(package("C"))+[ROOT/"deploy.py"])
        draw("offline")
    seal("packages")
    for a in ARMS:
        for mode in ("standard","stress"):
            install(a,mode,args.record)
    if args.scan:
        discovery = {a:scan(package(a)) for a in ARMS}
        if args.record:
            obj(ARCH/"discovery.json",discovery)
        print(discovery)
    if args.record:
        seal("offline",files(ARCH))
    seal("offline")


if __name__=="__main__":
    main()
