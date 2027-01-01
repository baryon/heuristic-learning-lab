"""Compare the export with the pre-export bytes under Landlock and a network filter."""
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
from host import ROOT,REPO,LAB,TASK,policy,task,runner,files,save,load,cases,receipt,sha,check

BLIND = LAB/"blind"
sys.path.insert(0,str(BLIND))
from scan import scan
from offline import parse_trace,playback

GEN = REPO/".agents/skills/build-adaptive-rgb"
PACK = REPO/".agents/skills/play-delta-water-pacts"
ARCH = ROOT/"offline"


def rebuild():
    receipt("package")
    name = load(ROOT/"delivery.json")["release"]
    check(name=="v0" and sha(policy(name))==sha(PACK/"scripts/policy.py"),"selected bytes")
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)/PACK.name
        cmd = [sys.executable,"-ISB",GEN/"scripts/bundle.py","--task",TASK.relative_to(REPO),
               "--policy",policy(name),"--expected",sha(policy(name)),"--version",name,
               "--route","hybrid","--weights","COEFFICIENTS","--out",out]
        subprocess.run(cmd,cwd=REPO,check=True)
        checksums = lambda d:{str(p.relative_to(d)):sha(p) for p in files(d)}
        check(checksums(PACK)==checksums(out),"package rebuild")
        subprocess.run([sys.executable,"-ISB",out/"scripts/check.py"],check=True)


def inspect(d,variant,reproduce):
    data = load(d/"episodes.json")
    text = (d/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,series = json.JSONDecoder().raw_decode(text)[0]
    check(task().info==info and data["variant"]==variant,"task")
    check(data["policy"]==sha(policy("v0")),"pre-export bytes")
    batch = [g for g in cases("offline") if g[0]==variant]
    check(len(batch)==len(series)==len(data["results"])==10,"ten games")
    records = []
    for (_,seed,case),result,view in zip(batch,data["results"],series,strict=True):
        check(set(view)=={"v0"},"single version")
        expected,frames = view["v0"]
        check(result.pop("latency_us") and result==expected,"archived replay")
        check(result["seed"]==seed and result["case"]==case,"opening")
        check(result["mode"]=="seccomp" and result["status"] in ("won","lost"),"filtered")
        check(len(frames)==result["steps"]==12,"steps")
        if reproduce:
            trace = []
            original,_ = runner.episode(task(),policy("v0"),seed,variant,trace)
            check(original==result and trace==frames,"export differs from selected policy")
            rgb = [base64.b64decode(f[0],validate=True) for f in frames]
            check(playback(PACK/"scripts/policy.py",rgb)==[f[1:] for f in frames],"RGB replay")
        records.append(dict(actions=[f[1] for f in frames],score=result["score"],trace=result["trace"],
                            won=result["status"]=="won"))
    return records


def install(mode,record):
    directory = ARCH/mode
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
        data = inspect(work/"batch",mode,True)
        if record:
            directory.mkdir(parents=True,exist_ok=False)
            for name in ("episodes.json","replay.html"):
                shutil.copyfile(work/"batch"/name,directory/name)
            save(directory/"evidence.json",dict(argv=args,guard=guard,processes=tree,seconds=duration,records=data))
        evidence = load(directory/"evidence.json")
        check(inspect(directory,mode,False)==data==evidence["records"],"archived batch differs")
        print(mode,"wins",sum(x["won"] for x in data),"matched steps",sum(len(x["actions"]) for x in data))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--scan",action="store_true")
    parser.add_argument("--forward",type=Path)
    args = parser.parse_args()
    rebuild()
    for mode in ("standard","stress"):
        install(mode,args.record)
    if args.scan:
        result = [scan(src) for src in (GEN,PACK)]
        if args.record:
            save(ARCH/"discovery.json",result)
        check(all(x["enabled"] and x["scope"]=="repo" for x in result),"discovery")
        print(result)
    if args.forward:
        for label,key,mode in [("natural","a","stress"),("explicit","b","standard")]:
            path = args.forward/key/"batch"
            data = inspect(path,mode,False)
            check(data==load(ARCH/mode/"evidence.json")["records"],"different invocation")
            if args.record:
                save(ARCH/(label+".json"),dict(mode=mode,episodes=load(path/"episodes.json"),records=data))
            print(label,"matched")
    if args.record:
        receipt("offline",[ROOT/"accept.py",*files(ARCH)])
    receipt("offline")


if __name__=="__main__":
    main()
