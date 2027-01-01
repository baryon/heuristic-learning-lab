"""Install only the exported bytes and the two task files in an isolated directory."""
import argparse
import base64
from collections import Counter
import json
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from organize import (ROOT,SKILLS,ARCH,STUDIES,TASK,G0,Study,check_package,require,
                      load,obj,sha,package_name,episode,load_task,keep)
from run import Worker,task_files
from scan import scan

START = {"standard":30010101,"stress":30010201}


def playback(policy,images):
    # This separate worker never receives an action, a seed, the task or a judge object.
    w = Worker(policy,len(images[0]))
    try:
        require(w.receive()==b"seccomp","worker filtering unavailable")
        return [w.decide(rgb) for rgb in images]
    finally:
        w.close()


def read_replay(path,source,policy,seed,variant):
    batch = load(path/"episodes.json")
    data = (path/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,series = json.JSONDecoder().raw_decode(data)[0]
    task = load_task(TASK)
    require(info==task.info and batch["variant"]==variant and batch["policy"]==sha(source)==sha(policy),"provenance")
    require(len(series)==len(batch["results"])==10,"batch length")
    actions,first = [],[]
    for i,(item,case) in enumerate(zip(series,batch["results"],strict=True)):
        require(len(item)==1,"one version")
        result,frames = next(iter(item.values()))
        orig = []
        expected,_ = episode(task,source,seed+i,variant,orig)
        require(result==expected=={k:v for k,v in case.items() if k!="latency_us"} and orig==frames,"export mismatch")
        require(result["mode"]=="seccomp" and result["status"] in ("won","lost"),"batch error")
        require(len(frames)==result["steps"]==len(case["latency_us"]),"incomplete")
        images = [base64.b64decode(f[0],validate=True) for f in frames]
        replies = playback(policy,images)
        require(replies==[f[1:] for f in frames],"RGB replay differs")
        first.append(replies[0][0])
        actions.append(len(images))
    return dict(episodes=len(actions),matched=sum(actions),wins=sum(r["status"]=="won" for r in batch["results"]),
                first_actions=first,distinct_first=len(set(first)))


def parse_trace(files):
    summary = []
    for f in sorted(files):
        log = f.read_text()
        execs = [line for line in log.splitlines() if line.startswith("execve(")]
        is_worker = any("worker.py" in l for l in execs)
        require(len(execs)==(1 if is_worker else 2),"unexpected process")
        require(all("/usr/bin/python3" in l for l in execs),"non-Python exec")
        # Establish the boundary at exec of G0. Some libcs try local name
        # service sockets at Python startup, even before the guard is loaded.
        pre,_,runtime = log.partition(execs[-1])
        verbs = Counter(re.findall(r"^(\w+)\(",runtime,re.M))
        preconnects = [l for l in pre.splitlines() if l.startswith("connect(")]
        require(all("nscd/socket" in l and " = -1 " in l for l in preconnects),"unexpected startup contact")
        require(not any(verbs[k] for k in ("connect","bind","listen","accept","accept4")),"network operation")
        sockets = [l for l in runtime.splitlines() if l.startswith("socket(")]
        require(all("EPERM" in line for line in sockets),"socket check")
        require(not any("AF_INET" in line for line in sockets),"IP connection attempt")
        require(verbs["socketpair"]==(0 if is_worker else 10),"unexpected IPC")
        require(not re.search(r'\.(gguf|onnx|safetensors|ckpt|pt)"',log),"model file")
        require("experiments/blind/studies" not in log and "/record/" not in log,"training data")
        summary.append(dict(role="worker" if is_worker else "batch",executions=len(execs),
                            failed_launcher_lookups=len(preconnects),denied_local_sockets=len(sockets),private_pairs=verbs["socketpair"]))
    require(len(summary)==11 and sum(d["role"]=="worker" for d in summary)==10,"tree")
    return sorted(summary,key=lambda x:x["role"])


def batch_export(skill,source,variant,seed,out=None):
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        folder = home/"clean"
        copy = folder/".agents"/"skills"/skill.name
        shutil.copytree(skill,copy)
        (folder/"task").mkdir()
        for name in task_files(TASK):
            shutil.copyfile(TASK/name,folder/"task"/name)
        args = [str((copy/"scripts/run.py").relative_to(folder)),"--task","task",
                "--episodes","10","--seed",str(seed),"--out","batch"]
        if variant=="stress":
            args.append("--stress")
        trace = home/"trace"
        cmd = ["/usr/bin/strace","-ff","-s","250","-e","trace=network,execve,openat",
               "-o",str(trace),sys.executable,"-ISB",str(ROOT/"guard.py"),*args]
        t = time.monotonic()
        res = subprocess.run(cmd,env={},cwd=folder,stdin=subprocess.DEVNULL,
                             capture_output=True,text=True,timeout=180)
        elapsed = time.monotonic()-t
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        require(res.returncode==0,(res.stdout,res.stderr))
        guard = json.loads(res.stdout.splitlines()[0])
        require(guard["env"]==0 and guard["script_unreadable"]==13,"guards")
        tree = parse_trace(home.glob("trace.*"))
        report = read_replay(folder/"batch",source,copy/"scripts/policy.py",seed,variant)
        if out is not None:
            for n in ("episodes.json","replay.html"):
                keep(out/variant/n,(folder/"batch"/n).read_bytes())
        return dict(**report,guard=guard,processes=tree,argv=args,seconds=elapsed,peak_child_kib=peak)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--host",action="store_true")
    args = cli.parse_args()
    name = package_name()
    skill = SKILLS/name
    pick = load(ARCH/"selection.json")
    s = Study(STUDIES/pick["selected"])
    meta = check_package(skill)
    source = s.policy(meta["version"])
    require(sha(skill/"manifest.json")==pick["manifest"] and meta["task"]==task_files(TASK),"selection")
    out = ROOT/"offline"
    reports = {}
    used = s.used | {load(ARCH/"task-lock.json")["example"]}
    for variant,start in START.items():
        for seed in range(start,start+10):
            case = s.judge().make(seed,variant).case_id
            require(case not in used and seed not in s.seeds,"offline overlap")
            used.add(case)
    for variant,seed in START.items():
        row = batch_export(skill,source,variant,seed,out if args.record else None)
        if not args.record:
            checks = read_replay(out/variant,source,skill/"scripts/policy.py",seed,variant)
            require(all(row[k]==v for k,v in checks.items()),"batch divergence")
        reports[variant] = row
        print(variant,row["wins"],"/10",row["matched"],"actions",row["distinct_first"],"different first actions")
    if args.host:
        reports["host"] = scan(skill)
        require(reports["host"]["enabled"],"host disabled")
        print(reports["host"])
    if args.record:
        obj(out/"report.json",reports)
    else:
        prior = load(out/"report.json")
        for variant in START:
            for key in ("episodes","matched","wins","first_actions","distinct_first","argv"):
                require(prior[variant][key]==reports[variant][key],"archive mismatch")


if __name__=="__main__":
    main()
