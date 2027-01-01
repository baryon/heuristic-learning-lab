"""T39 exports and offline RGB replay checks, adapted from T38 delivery."""
import base64
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *

BLIND = ROOT.parent/"blind"
sys.path.insert(0,str(BLIND))
# T30 imports G0's distinct metrics.py by its top-level module name.
induction_metrics = sys.modules.pop("metrics")
try:
    from offline import parse_trace,playback
    from scan import scan
finally:
    sys.modules["metrics"] = induction_metrics


def package(i,a):
    return SKILLS/NAME if (i,a)==("1","A") else folder(i)/"packages"/a/NAME


def archived(i,a,mode):
    return folder(i)/"offline"/a/mode


def install(i,v,target,write):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/NAME
        size = export(i,v,p)
        if write and not target.exists():
            shutil.copytree(p,target)
        require(listing(p)==listing(target),"package bytes")
    meta_ = runner.check_package(target)
    require(meta_["task"]==runner.task_files(TASK) and meta_["version"]==v,"identity")
    require(meta_["route"]==meta(i,v)["route"] and meta_["weights"]==load(journal(i,v))["package"]["weights"],"route")
    if meta_["route"]=="code":
        require(meta_["weights"]==dict(parameters=0,bytes=0),"unexpected weights")
    else:
        require(0<meta_["weights"]["parameters"]<=8192,"learned weight count")
    subprocess.run([sys.executable,"-ISB",target/"scripts/check.py"],check=True,stdout=subprocess.PIPE)
    return dict(bytes=size,policy=sha(target/"scripts/policy.py"),weights=meta_["weights"],route=meta_["route"])


def inspect_batch(i,v,path,mode,rerun):
    d = load(path/"episodes.json")
    require(d["variant"]==mode and d["policy"]==sha(policy(i,v)),"policy")
    payload = (path/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,episodes = json.JSONDecoder().raw_decode(payload)[0]
    judge = J
    require(info==judge.info,"title and legend")
    batch = [(s,c) for m,s,c in cases(i,"offline") if m==mode]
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
            original,_ = runner.episode(judge,policy(i,v),seed,mode,expected)
            require(original==r and frames==expected,"pre-export mismatch")
            rgb = [base64.b64decode(f[0]) for f in frames]
            require(playback(policy(i,v),rgb)==[f[1:] for f in frames],"inference")
        reports.append({k:r[k] for k in ("trace","steps","status","score")})
    return reports


def trial(i,v,target,mode,out=None,timeout=180):
    seed = next(s for m,s,_ in cases(i,"offline") if m==mode)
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
        require(all(str(ROOT) not in log.read_text() for log in logs),"research archive")
        processes = parse_trace(logs)
        batches = inspect_batch(i,v,clean/"batch",mode,True)
        evidence = dict(args=args,guard=guard,processes=processes,records=batches)
        if out:
            out.mkdir(parents=True,exist_ok=True)
            for f in ("replay.html","episodes.json"):
                if not (out/f).exists():
                    shutil.copyfile(clean/"batch"/f,out/f)
            if not (out/"evidence.json").exists():
                obj(out/"evidence.json",evidence)
        return evidence


def accepted(fn):
    try:
        return dict(ok=True,data=fn())
    except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,KeyError,AssertionError) as e:
        return dict(ok=False,reason=type(e).__name__,details=str(e)[:400])


def verify_package(i,a,v,write):
    target = package(i,a)
    identity = install(i,v,target,write)
    for m in MODES:
        p = archived(i,a,m)
        current = trial(i,v,target,m,p if write else None)
        records_ = inspect_batch(i,v,p,m,False)
        require(current["records"]==records_==load(p/"evidence.json")["records"],"stored batch")
    return identity


def release(i,write):
    record("summary")
    selection = load(ROOT/"freeze.json")[i]
    result = {}
    files = []
    for a,v in selection["best"].items():
        if v is None:
            result[a] = dict(delivered=False,why="neither version qualified")
            continue
        if not valid(i,"blind",v):
            result[a] = dict(delivered=False,why="blind resource or execution failure")
            continue
        test = accepted(lambda:verify_package(i,a,v,write))
        dest = package(i,a)
        if dest.is_dir():
            files.append(dest)
        if (folder(i)/"offline"/a).is_dir():
            files.append(folder(i)/"offline"/a)
        if write and test["ok"]:
            obj(folder(i)/"discovery"/(a+".json"),accepted(lambda:scan(dest)))
        if test["ok"]:
            files.append(folder(i)/"discovery"/(a+".json"))
        result[a] = dict(delivered=test["ok"],version=v,offline=test,
                         destination=str(dest.relative_to(REPO)) if test["ok"] else None)
        print(i,v,result[a],flush=True)
    p = folder(i)/"delivery.json"
    if write:
        obj(p,result)
    require(result==load(p),"delivery")
    record(i+"-delivery",[p]+files)


if __name__=="__main__":
    for i in REPS:
        release(i,"--record" in sys.argv)
