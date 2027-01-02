"""Isolated T45 execution. Save actual arms and all feasible single-switch dates."""
import sys
import resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan45 import *


def path(m,a):
    return HERE/"results"/m/(a+".json.gz")


def entry(args):
    d,m,a,change = args
    game = W.Adoption(d,m)
    worker = None
    r = dict(obs=game.obs,actions=[],error=None,mode=None,us=[],cold=0,forced=change)
    try:
        start = time.perf_counter_ns()
        worker = runner.Worker(source(a),189)
        resource.prlimit(worker.process.pid,resource.RLIMIT_AS,(256<<20,256<<20))
        r["mode"] = worker.receive().decode()
        r["cold"] = (time.perf_counter_ns()-start)//1000
        require(r["mode"]=="seccomp","isolation")
        for t in range(LIMIT+1):
            rgb = game.image()
            start = time.perf_counter_ns()
            act,why = worker.decide(rgb)
            us = (time.perf_counter_ns()-start)//1000
            require(us<=2000000,"time")
            j = change[1] if change and t==change[0] else act[0]
            game.step([j,*act[1:]])
            r["actions"].append([act,why])
            r["us"].append(us)
        require(game.status in ("won","lost"),"terminal")
    except (OSError,ValueError,IndexError,KeyError,TypeError) as e:
        r["error"] = [type(e).__name__,str(e)]
    finally:
        if worker:
            worker.close()
    return r


def injection(o):
    return [o["t"],o["k"]] if o else None


def check(d,m,a,r,v,o):
    evidence(d,m,r)
    if r["error"] or v["error"]:
        return
    require(r["forced"]==(injection(o) if a in ("W","O") else None),"host override")
    if a=="I":
        prev.check(d,m,v,a,r)
        return
    if not o:
        require(v["obs"]==r["obs"] and v["actions"]==r["actions"],"untouched")
        return
    t,k = o["t"],o["k"]
    require(v["obs"][:t]==r["obs"][:t] and v["actions"][:t]==r["actions"][:t],"early effect")
    act,reason = r["actions"][t]
    ref,why = v["actions"][t]
    require(ref[0]==o["default"] and act[1:]==ref[1:] and r["obs"][t][0]==k,"fork")
    if a in ("W","O"):
        require((act,reason)==(ref,why),"override only")
    else:
        marker = {"T":"改测分歧格，原定格 ","S":"提案稳定后改测，原定格 ","P":"按条件改测，原定格 "}[a]
        require(act[0]==k and reason==marker+str(ref[0])+"。"+why,"target")
        require(sum(w.startswith(marker) for x,w in r["actions"])==1,"once")


def run(group,replay=False):
    require(group in ("VIT","SPWO"),"stage")
    seal("draw" if group=="VIT" else "VIT")
    rows,coins = devices(),load(HERE/"coins.json")
    with pool() as workers:
        for m in MODES:
            for a in group:
                p,tag = path(m,a),m+"-"+a
                if p.exists() and not replay:
                    seal(tag)
                    continue
                if a!="V":
                    refs = read(path(m,"V"))
                    plan = [select(opportunities(v),a,c,v,d) for v,c,d in zip(refs,coins,rows,strict=True)]
                else:
                    plan = [None]*N
                jobs = [(d,m,a,injection(o) if a in ("W","O") else None) for d,o in zip(rows,plan)]
                results = list(workers.map(entry,jobs,chunksize=2))
                for i,(d,r,o) in enumerate(zip(rows,results,plan,strict=True)):
                    check(d,m,a,r,refs[i] if a!="V" else r,o)
                if replay:
                    for x,y in zip(results,read(p),strict=True):
                        compare(x,y,tag)
                else:
                    save(p,results)
                seal(tag,[p])
                print(tag,len(results),"errors",sum(bool(r["error"]) for r in results),flush=True)
    seal(group,[path(m,a) for m in MODES for a in group])


def blocks():
    return [(m,i) for m in MODES for i in range(0,N,CHUNK)]


def forkfile(m,i):
    return HERE/"alternatives"/m/f"{i+1:03d}.json.gz"


def jobs_for(rows,refs,i):
    return [(n,o) for n in range(i,i+CHUNK) for o in opportunities(refs[n])]


def forks(replay=False):
    seal("SPWO")
    rows = devices()
    with pool() as workers:
        for m in MODES:
            refs = read(path(m,"V"))
            count,errors = 0,0
            for i in range(0,N,CHUNK):
                p,tag = forkfile(m,i),m+"-all-"+str(i+1)
                if p.exists() and not replay:
                    seal(tag)
                    continue
                keys = jobs_for(rows,refs,i)
                jobs = [(rows[n],m,"W",injection(o)) for n,o in keys]
                batch = []
                for (n,o),r in zip(keys,workers.map(entry,jobs,chunksize=2),strict=True):
                    check(rows[n],m,"W",r,refs[n],o)
                    batch.append([n,o["t"],r])
                    errors += bool(r["error"])
                if replay:
                    for (n,t,r),(k,u,s) in zip(batch,read(p),strict=True):
                        require((n,t)==(k,u),tag)
                        compare(r,s,tag)
                else:
                    save(p,batch)
                seal(tag,[p])
                count += len(batch)
            print(m,"alternatives",count,"errors",errors,flush=True)
    seal("forks",[forkfile(m,i) for m,i in blocks()])


if __name__=="__main__":
    if sys.argv[1]=="forks":
        forks()
    else:
        run(sys.argv[1])
