"""Host orchestration. A single program per execution with an isolated RGB worker."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import *

W = runner.load_task(TASK)


def prepare():
    freeze()
    files = [HERE/n for n in ("study.py","metrics41.py","test_study.py","mechanism.md",
                              "task/judge.py","task/task.json")]
    seal("design",files)


def casefile():
    return HERE/"devices.json"


def draw(check=False):
    seal("design")
    p = casefile()
    if not check and not p.exists():
        rng = secrets.SystemRandom()
        old = rng.sample(available(),N)
        seeds = rng.sample(range(100,2**62),N)
        kinds = ["notch","echo"]*(N//2)
        rng.shuffle(kinds)
        obj(p,[W.build(t,s,k) for t,s,k in zip(old,seeds,kinds)])
    seal("draw",[p])
    cases = load(p)
    keys = {tuple(d["old"]) for d in cases}
    require(len(keys)==len(cases)==N==len({d["seed"] for d in cases}),"devices")
    require(keys<=set(available()),"overlap")
    require(set(W.production())==set(J.population()) and len(W.catalogue())==7056,"family")
    require(sum(d["kind"]=="notch" for d in cases)==N//2,"subgroups")
    for d in cases:
        old = tuple(d["old"])
        require(d==W.build(old,int(d["seed"]),d["kind"]),"sample")
        require(tuple(d["K"]) in W.catalogue() and tuple(d["X"]) not in W.catalogue(),"change")
        require(all(old!=tuple(d[m]) for m in "KX"),"identical device")
        require(5<=d["start"]<=12 and sorted(d["order"])==list(range(49)),"draw")
    return cases


def offline(cases,check=False):
    # Use disjoint production devices outside the 400 paired blocks.
    f = HERE/"offline-cases.json"
    used = {tuple(d["old"]) for d in cases}
    if not check and not f.exists():
        first = {}
        exclude = set(used)
        for mode in ("standard","stress"):
            while True:
                s = secrets.randbelow(2**62)
                ids = {tuple(W.make(s+n,mode).spec["old"]) for n in range(10)}
                if len(ids)==10 and not ids&exclude:
                    break
            first[mode] = str(s)
            exclude.update(ids)
        obj(f,first)
    seal("offline-draw",[f])
    for m,s in load(f).items():
        for j in range(10):
            key = tuple(W.make(int(s)+j,m).spec["old"])
            require(key not in used,"offline overlap")
            used.add(key)
    require(len(used)==N+20,"offline sample")


def actual(a,act,d,obs):
    if a!="R" or act[4]!="test":
        return act[0]
    # A permutation sampled before the trial. Skip already observed positions.
    seen = {j for j,v in obs}
    return next(j for j in d["order"] if j not in seen)


def entry(params):
    d,m,a = params
    b = W.Watch(d,m)
    worker = None
    r = dict(decisions=[],obs=b.obs,us=[],error=None,mode=None,cold=0)
    try:
        start = time.perf_counter_ns()
        worker = runner.Worker(policy_path(a),189)
        r["mode"] = worker.receive().decode()
        r["cold"] = (time.perf_counter_ns()-start)//1000
        require(r["mode"]=="seccomp","isolation")
        for n in range(LIMIT+1):
            rgb = b.image()
            start = time.perf_counter_ns()
            action,reason = worker.decide(rgb)
            elapsed = (time.perf_counter_ns()-start)//1000
            if elapsed>2000000:
                raise TimeoutError("single action")
            point = actual(a,action,d,b.obs)
            b.step([point,*action[1:]])
            r["decisions"].append([action,reason])
            r["us"].append(elapsed)
        require(b.status in ("won","lost"),"no terminal")
    except (OSError,TypeError,KeyError,ValueError,IndexError) as ex:
        r["error"] = [type(ex).__name__,str(ex)]
    finally:
        if worker:
            worker.close()
    return r


def path(a,m):
    return HERE/"results"/a/(m+".json")


def evaluate(check=False):
    cases = draw(True)
    seal("offline-draw")
    with pool() as workers:
        for a in ARMS:
            for m in MODES:
                f = path(a,m)
                if not check and f.exists():
                    seal("run-"+a+m)
                    continue
                out = list(workers.map(entry,((d,m,a) for d in cases),chunksize=2))
                if check:
                    for i,(r,t) in enumerate(zip(out,load(f),strict=True)):
                        for name in ("decisions","obs","error","mode"):
                            require(r[name]==t[name],(i,m,a,name))
                else:
                    obj(f,out)
                seal("run-"+a+m,[f])
                print(a,m,len(out),"errors",sum(bool(r["error"]) for r in out),flush=True)


if __name__=="__main__":
    cmd = sys.argv[1]
    if cmd=="lock":
        prepare()
    elif cmd=="draw":
        offline(draw())
    elif cmd=="run":
        evaluate()
