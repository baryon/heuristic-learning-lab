"""Run all closed and open-loop treatments with the same frozen RGB worker."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *


def trial(job):
    (m,s,k),plan,a = job
    b = J.make(int(s),m)
    require(k==b.case_id and [[j,b.table[j]] for j in b.exposed]==plan["initial"],"identity")
    out = dict(actions=[],observed=[],wall_us=[],cold_us=0,error=None)
    worker = None
    try:
        start = time.perf_counter_ns()
        worker = runner.Worker(INFER,len(b.image()))
        out["mode"] = worker.receive().decode()
        out["cold_us"] = (time.perf_counter_ns()-start)//1000
        require(out["mode"]=="seccomp","worker")
        for step in range(5):
            image = b.image()
            start = time.perf_counter_ns()
            action,reason = worker.decide(image)
            elapsed = (time.perf_counter_ns()-start)//1000
            proposed,table,controls = action
            if elapsed>2000000:
                raise TimeoutError("2 seconds")
            require(type(proposed)==int and 0<=proposed<49 and proposed not in b.exposed,"probe")
            require(len(table)==49 and all(type(x)==int and 0<=x<=9 for x in table),"table")
            require(len(controls)==7 and all(type(x)==int and 0<=x<7 for x in controls),"settings")
            out["actions"].append([action,reason])
            out["wall_us"].append(elapsed)
            if step<4:
                j = proposed if a=="A" else plan[a][step]
                b.step([j,table,controls])
                out["observed"].append([j,b.table[j]])
    except (ValueError,TypeError,OSError,IndexError) as ex:
        out["error"] = [type(ex).__name__,str(ex)]
    finally:
        if worker:
            worker.close()
    return out


def filename(a):
    return HERE/"runs"/(a+".json")


def evaluate(check=False):
    stamp("plans")
    games = load(HERE/"cases.json")
    plans = load(HERE/"plans.json")
    with pool() as p:
        for a in ARMS:
            f = filename(a)
            if not check and f.exists():
                stamp("trials-"+a)
                continue
            jobs = [(game,plan,a) for game,plan in zip(games,plans,strict=True)]
            results = list(p.map(trial,jobs,chunksize=4))
            if check:
                for n,(x,y) in enumerate(zip(results,load(f),strict=True)):
                    for name in ("actions","observed","mode","error"):
                        require(x.get(name)==y.get(name),(a,n,name))
            else:
                obj(f,results)
            stamp("trials-"+a,[f])
            print(a,len(results),"trials",sum(bool(r["error"]) for r in results),"errors",flush=True)


if __name__=="__main__":
    evaluate("--replay" in sys.argv)
