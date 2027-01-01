"""T38 route-aware exports, clean offline trials, and final release after failure injection."""
import ast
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
routes_metrics = sys.modules.pop("metrics")
try:
    from offline import parse_trace,playback
    from scan import scan
finally:
    sys.modules["metrics"] = routes_metrics


def name(i):
    return "play-"+task(i).info["id"]


def package(i,a):
    return root(i)/"packages"/a/name(i)


def archived(i,a,mode):
    return root(i)/"offline"/a/mode


def install(i,v,target,write):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/name(i)
        size = build(i,v,p)
        if write and not target.exists():
            shutil.copytree(p,target)
        check(hashes(p)==hashes(target),"package bytes")
    meta_ = runner.check_package(target)
    check(meta_["task"]==runner.task_files(taskdir(i)) and meta_["version"]==v,"identity")
    check(meta_["route"]==meta(i,v)["route"] and meta_["weights"]==weights(i,v),"route")
    if meta_["route"]=="code":
        check(meta_["weights"]==dict(parameters=0,bytes=0),"unexpected weights")
    else:
        check(0<meta_["weights"]["parameters"]<=8192,"learned weight count")
    subprocess.run([sys.executable,"-ISB",target/"scripts/check.py"],check=True,stdout=subprocess.PIPE)
    return dict(bytes=size,policy=digest(target/"scripts/policy.py"),weights=meta_["weights"],route=meta_["route"])


def inspect_batch(i,v,path,mode,rerun):
    d = load(path/"episodes.json")
    check(d["variant"]==mode and d["policy"]==digest(src(i,v)),"policy")
    payload = (path/"replay.html").read_text().split("const [info,episodes]=",1)[1]
    info,episodes = json.JSONDecoder().raw_decode(payload)[0]
    judge = task(i)
    check(info==judge.info,"title and legend")
    cases = [(s,c) for m,s,c in pairs(i,"offline") if m==mode]
    check(len(episodes)==len(d["results"])==len(cases)==10,"ten episodes")
    reports = []
    for (seed,case),packet,r in zip(cases,episodes,d["results"],strict=True):
        check(list(packet)==[v],"single policy")
        result,frames = packet[v]
        timings = r.pop("latency_us")
        check(r==result and r["seed"]==seed and r["case"]==case,"case")
        check(len(frames)==len(timings)==r["steps"]==info["limit"],"steps")
        check(r["status"] in ("won","lost") and r["mode"]=="seccomp","execution")
        if rerun:
            expected = []
            original,_ = runner.episode(judge,src(i,v),seed,mode,expected)
            check(original==r and frames==expected,"pre-export mismatch")
            rgb = [base64.b64decode(f[0]) for f in frames]
            check(playback(src(i,v),rgb)==[f[1:] for f in frames],"inference")
        reports.append({k:r[k] for k in ("trace","steps","status","score")})
    return reports


def trial(i,v,target,mode,out=None,timeout=180):
    seed = next(s for m,s,_ in pairs(i,"offline") if m==mode)
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        clean = base/"clean"
        pack = clean/".agents/skills"/target.name
        shutil.copytree(target,pack)
        (clean/"task").mkdir()
        for f in ("task.json","judge.py"):
            shutil.copyfile(taskdir(i)/f,clean/"task"/f)
        args = [str((pack/"scripts/run.py").relative_to(clean)),"--task","task","--seed",str(seed),
                "--episodes","10","--out","batch"]+(["--stress"] if mode=="stress" else [])
        cmd = ["/usr/bin/strace","-ff","-s","250","-e","trace=network,execve,openat","-o",
               str(base/"trace"),sys.executable,"-ISB",BLIND/"guard.py",*args]
        result = subprocess.run(cmd,cwd=clean,env={},stdin=subprocess.DEVNULL,capture_output=True,
                                text=True,timeout=timeout)
        if result.returncode:
            raise RuntimeError(result.stderr[-300:])
        guard = json.loads(result.stdout.splitlines()[0])
        check(guard["env"]==0 and guard["script_unreadable"]==13,"guard")
        logs = list(base.glob("trace.*"))
        check(all(str(ROOT) not in log.read_text() for log in logs),"research archive")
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


def resolve(candidate,status,baseline):
    if candidate!=BASE and status["ok"]:
        return candidate
    return BASE if baseline["ok"] else None


def verify_package(i,a,v,write):
    target = package(i,a)
    identity = install(i,v,target,write)
    for m in MODES:
        p = archived(i,a,m)
        current = trial(i,v,target,m,p if write else None)
        records_ = inspect_batch(i,v,p,m,False)
        check(current["records"]==records_==load(p/"evidence.json")["records"],"stored batch")
    return identity


def inject(i,v,target,base):
    # Same launch and release path as the real clean-room acceptance.
    with tempfile.TemporaryDirectory() as d:
        copy = Path(d)/name(i)
        shutil.copytree(target,copy)
        f = copy/"scripts/policy.py"
        f.write_bytes(f.read_bytes()+b"\n# mutated copy\n")
        bad = accepted(lambda: trial(i,v,copy,"stress"))
        check(not bad["ok"] and "package file changed" in bad["details"],"corruption")
        slow = accepted(lambda: trial(i,v,target,"stress",timeout=0))
        check(not slow["ok"] and slow["reason"]=="TimeoutExpired","timeout")
        report = {}
        for key,err in (("corrupt",bad),("timeout",slow)):
            outcome = resolve(v,err,base)
            check(outcome==(BASE if base["ok"] else None) and resolve(v,err,bad) is None,"fail closed")
            report[key] = dict(error=err["reason"],fallback=outcome,both_failed=None)
        return report


def baseline(i,write):
    draw(i,"offline")
    row = accepted(lambda:verify_package(i,"base",BASE,write))
    path = root(i)/"baseline.json"
    if write:
        obj(path,row)
        receipt(i+"-baseline",[path,root(i)/"packages/base",root(i)/"offline/base"])
    check(load(path)==row,(i,"baseline",row))
    print("baseline",i,row["ok"],flush=True)


def release(i,write,discover=False):
    base = load(root(i)/"baseline.json")
    receipt(i+"-baseline")
    study = load(ROOT/"summary.json")["studies"][i]
    result = {}
    for a in ARMS:
        chosen = study["best"][a]
        candidate = gate(i,chosen)
        check(study["gate"][a]==candidate,"blind gate")
        accepted_ = accepted(lambda:verify_package(i,a,candidate,write))
        final = resolve(candidate,accepted_,base)
        if candidate==BASE and not accepted_["ok"] and final==BASE:
            # A failed copy of the baseline may still use the independently tested base export.
            loc = package(i,BASE)
        elif final and final!=candidate:
            loc = package(i,BASE)
        else:
            loc = package(i,a)
        if final:
            dest = SKILLS/name(i) if i[1]=="1" and a=="A" else root(i)/"delivered"/a/name(i)
            install(i,final,dest,write)
            check(hashes(dest)==hashes(loc),"delivered version")
            if discover:
                scan_result = accepted(lambda:scan(dest))
                obj(root(i)/"discovery"/(a+".json"),scan_result)
        tests = inject(i,candidate,package(i,a),base) if accepted_["ok"] else None
        result[a] = dict(selected=chosen,admitted=candidate,offline=accepted_,delivered=final,
                         injection=tests,destination=str(dest.relative_to(REPO)) if final else None)
        print(i,a,chosen,candidate,final,flush=True)
    path = root(i)/"delivery.json"
    if write:
        obj(path,result)
        receipt(i+"-delivery",[path,root(i)/"packages",root(i)/"offline",root(i)/"discovery"]+
                [REPO/r["destination"] for r in result.values() if r["delivered"]])
    check(load(path)==result,(i,result))


if __name__=="__main__":
    for i in IDS:
        if "base" in sys.argv:
            baseline(i,"--record" in sys.argv)
        else:
            release(i,"--record" in sys.argv,"--scan" in sys.argv)
