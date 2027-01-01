"""Offline T41 acceptance using the unchanged bundler and T39 trace checks."""
from pathlib import Path
import base64
import os
import subprocess
import sys
from argparse import Namespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
BLIND = HERE.parent/"blind"
sys.path.insert(0,str(BLIND))
# The older guard imports a distinct lab.py from the G0 runtime.
adaptivity_lab = sys.modules.pop("lab")
try:
    from offline import parse_trace,playback
finally:
    sys.modules["lab"] = adaptivity_lab
from scan import scan
sys.path.insert(0,str(HERE))


def start(mode):
    return int(load(HERE/"offline-cases.json")[mode])


def install(write):
    wd = Path.cwd()
    with tempfile.TemporaryDirectory() as d:
        target = Path(d)/NAME
        try:
            os.chdir(REPO)
            size = prior.bundle.build(Namespace(task=TASK.relative_to(REPO),policy=policy_path("A"),
                expected=sha(policy_path("A")),out=target,version="A",route="code",
                weights=None,max_parameters=8192,max_bytes=524288))
        finally:
            os.chdir(wd)
        if write and not DEPLOY.exists():
            shutil.copytree(target,DEPLOY)
        require(prior.listing(target)==prior.listing(DEPLOY),"skill bytes")
    manifest = runner.check_package(DEPLOY)
    require(manifest["task"]==runner.task_files(TASK),"task bytes")
    require(sha(DEPLOY/"scripts/policy.py")==sha(policy_path("A")),"selection")
    subprocess.run([sys.executable,"-ISB",DEPLOY/"scripts/check.py"],check=True)
    return size


def inspect_batch(path,mode,rerun):
    v = "A"
    d = load(path/"episodes.json")
    require(d["variant"]==mode and d["policy"]==sha(policy_path("A")),"policy")
    payload = (path/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,episodes = json.JSONDecoder().raw_decode(payload)[0]
    judge = W
    require(info==judge.info,"title and legend")
    batch = [(s,W.make(s,mode).case_id) for s in range(start(mode),start(mode)+10)]
    require(len(episodes)==len(d["results"])==len(batch)==10,"ten episodes")
    reports = []
    for (seed,case),packet,r in zip(batch,episodes,d["results"],strict=True):
        require(list(packet)==[v],"single policy")
        result,frames = packet[v]
        timings = r.pop("latency_us")
        require(r==result and r["seed"]==seed and r["case"]==case,"case")
        require(len(frames)==len(timings)==r["steps"]==info["limit"],"steps")
        require(r["status"] in ("won","lost") and r["mode"]=="seccomp","execution")
        if rerun:
            expected = []
            original,_ = runner.episode(judge,policy_path("A"),seed,mode,expected)
            require(original==r and frames==expected,"pre-export mismatch")
            rgb = [base64.b64decode(f[0]) for f in frames]
            require(playback(policy_path("A"),rgb)==[f[1:] for f in frames],"inference")
        reports.append({k:r[k] for k in ("trace","steps","status","score")})
    return reports


def trial(target,mode,out=None,timeout=180):
    seed = start(mode)
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        clean = base/"clean"
        pack = clean/".agents/skills"/target.name
        shutil.copytree(target,pack)
        (clean/"task").mkdir()
        for f in ("task.json","judge.py"):
            shutil.copyfile(TASK/f,clean/"task"/f)
        args = [str((pack/"scripts/run.py").relative_to(clean)),"--task","task","--seed",str(seed),
                "--episodes","10","--out","batch"]+(["--stress"] if mode=="stress" else [])
        cmd = ["/usr/bin/strace","-ff","-s","250","-e","trace=network,execve,openat","-o",
               str(base/"trace"),sys.executable,"-ISB",BLIND/"guard.py",*args]
        result = subprocess.run(cmd,cwd=clean,env={},stdin=subprocess.DEVNULL,capture_output=True,
                                text=True,timeout=timeout)
        if result.returncode:
            raise RuntimeError(result.stderr[-300:])
        guard = json.loads(result.stdout.splitlines()[0])
        require(guard["env"]==0 and guard["script_unreadable"]==13,"guard")
        logs = list(base.glob("trace.*"))
        require(all(str(HERE) not in log.read_text() for log in logs),"research archive")
        processes = parse_trace(logs)
        batches = inspect_batch(clean/"batch",mode,True)
        evidence = dict(args=args,guard=guard,processes=processes,records=batches)
        if out:
            out.mkdir(parents=True,exist_ok=True)
            for f in ("replay.html","episodes.json"):
                if not (out/f).exists():
                    shutil.copyfile(clean/"batch"/f,out/f)
            if not (out/"evidence.json").exists():
                obj(out/"evidence.json",evidence)
        return evidence


def release(write=False,full=False):
    seal("scored")
    seal("program")
    size = install(write)
    where = HERE/"offline"
    if write:
        obj(where/"scan.json",scan(DEPLOY))
    require(load(where/"scan.json")["enabled"],"discovery")
    for mode in ("standard","stress"):
        f = where/mode
        if full or write:
            results = trial(DEPLOY,mode,f if write else None)
            require(results["records"]==load(f/"evidence.json")["records"],"guarded run")
        rows = inspect_batch(f,mode,False)
        require(rows==load(f/"evidence.json")["records"],"stored")
        print(mode,start(mode),sum(r["status"]=="won" for r in rows),"wins",size,"bytes")
    seal("release",[p/k for p in (where,DEPLOY) for k in prior.listing(p)])


if __name__=="__main__":
    release("--record" in sys.argv,True)
