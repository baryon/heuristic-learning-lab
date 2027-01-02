"""Identical evidence contracts for T42. Store the common parts once, all releases in full."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from design import *


def digits(iterable):
    return "".join(map(str,iterable))


def location(phase,m,a):
    return HERE/"results"/phase/m/(a+".json")


def entry(job):
    d,m,a = job
    game = W.Adoption(d,m)
    worker = None
    decisions,us,shared = [],[],[]
    r = dict(error=None,mode=None,cold=0,decisions=decisions,us=us)
    h = hashlib.sha256()
    try:
        start = time.perf_counter_ns()
        worker = runner.Worker(source(a),189)
        r["mode"] = worker.receive().decode()
        r["cold"] = (time.perf_counter_ns()-start)//1000
        require(r["mode"]=="seccomp","worker isolation")
        for t in range(LIMIT+1):
            rgb = game.image()
            start = time.perf_counter_ns()
            act,reason = worker.decide(rgb)
            elapsed = (time.perf_counter_ns()-start)//1000
            if elapsed>2000000:
                raise TimeoutError("two seconds")
            game.step(act)
            j,table,ctrl,state,req,model,nb,mask,candidate,event,origin,score = act
            shared.append([j,state,req,model,nb,mask,digits(candidate),reason.split("。",1)[1]])
            h.update(rgb+encode(shared[-1]))
            decisions.append([digits(table),digits(ctrl),event,origin,score])
            us.append(elapsed)
    except (OSError,IndexError,ValueError,TypeError,KeyError) as ex:
        r["error"] = [type(ex).__name__,str(ex)]
    finally:
        if worker:
            worker.close()
    if a=="I" or r["error"]:
        r.update(proposals=shared,obs=game.obs)
    r["common"] = h.hexdigest()
    return r


def check_history(r,old):
    require(old["obs"]==r["obs"],"T41 sequence")
    for dec,pr,(action,reason) in zip(r["decisions"],r["proposals"],old["decisions"],strict=True):
        j,t,c,state,req,model,nb,mask = action
        require(pr==[j,state,req,model,nb,mask,digits(t),reason] and dec[:2]==[digits(t),digits(c)],
                "T41 proposal/decision")


def same(records,reference,phase,m,a):
    require(len(records)==len(reference)==N,"block size")
    if phase=="history" and a=="I":
        for x,y in zip(records,load(OLD/"results/A"/(m+".json")),strict=True):
            if not x["error"]:
                check_history(x,y)
    for r,i in zip(records,reference):
        if not r["error"]:
            require(r["mode"]=="seccomp" and len(r["decisions"])==len(r["us"])==LIMIT+1,"execution")
            require(r["common"]==i["common"],"unequal evidence or candidate")


def run(arms,check=False):
    seal("draw")
    if arms!="I":
        seal("common")
    with pool() as workers:
        for phase,modes in PHASES.items():
            devices = cases(phase)
            for m in modes:
                for a in arms:
                    tag = "-".join((phase,m,a))
                    p = location(phase,m,a)
                    if not check and p.exists():
                        seal(tag)
                        continue
                    jobs = ((d,m,a) for d in devices)
                    rows = list(workers.map(entry,jobs,chunksize=2))
                    same(rows,rows if a=="I" else load(location(phase,m,"I")),phase,m,a)
                    if check:
                        for x,y in zip(rows,load(p),strict=True):
                            for key in ("cold","us"):
                                x.pop(key)
                                y.pop(key)
                            require(x==y,"replay "+tag)
                    else:
                        obj(p,rows)
                    seal(tag,[p])
                    print(tag,len(rows),"trials",sum(bool(r["error"]) for r in rows),"errors",flush=True)
    group = "common" if arms=="I" else "alternatives"
    seal(group,[location(phase,m,a) for phase,modes in PHASES.items() for m in modes for a in arms])


if __name__=="__main__":
    run("I" if sys.argv[1]=="proposals" else "VLD")
