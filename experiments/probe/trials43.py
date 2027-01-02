"""Isolated on-policy trials and complete forks of one step on X."""
from pathlib import Path
import sys
import gzip
import resource
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan43 import *


def path(m,a):
    return HERE/"results"/m/(a+".json.gz")


def save(p,x):
    keep(p,gzip.compress(encode(x),compresslevel=4,mtime=0))


def read(p):
    with gzip.open(p,"rt",encoding="utf-8") as f:
        return json.load(f)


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


def opportunity(d,v):
    """Using only the prefix, reconstruct the first divergence allowed by the protocol."""
    checked = False
    for t,(act,why) in enumerate(v["actions"]):
        if act[3]!=2:
            checked = False
            begin = t
            continue
        if v["actions"][t-1][0][4]=="recheck":
            checked = True
        j,new = act[0],act[8]
        if not checked or act[4]!="test" or new==act[1] or new[j]!=d["old"][j]:
            continue
        used = {k for k,z in v["obs"][begin:t]}
        choices = sorted(set(range(49))-used-{j})
        gaps = {k:abs(new[k]-d["old"][k]) for k in choices if new[k]!=d["old"][k]}
        if gaps:
            return dict(t=t,default=j,choices=choices,diff=list(gaps),
                        T=min(gaps,key=lambda k:(-gaps[k],k)),
                        R=next(k for k in d["order"] if k in choices))
    return None


def schedule(d,v,a):
    o = opportunity(d,v)
    return [o["t"],o["R"]] if o and a=="R" else None


def evidence(d,m,r):
    if not r["error"]:
        require(r["mode"]=="seccomp" and len(r["actions"])==len(r["us"])==29,"complete")
    g = W.Adoption(d,m)
    for t,(act,why) in enumerate(r["actions"]):
        change = r["forced"]
        j = change[1] if change and t==change[0] else act[0]
        g.step([j,*act[1:]])
    require(g.obs==r["obs"],"sensor")


def check(d,m,v,a,r,override=None):
    evidence(d,m,r)
    if v["error"] or r["error"]:
        return
    if a=="I":
        require(v["obs"]==r["obs"],"shared probes")
        for (x,_),(y,_) in zip(v["actions"],r["actions"],strict=True):
            require(x[0]==y[0] and x[3:9]==y[3:9] and y[1]==y[8],"shared proposals")
        return
    o = opportunity(d,v)
    if not o:
        require(v["obs"]==r["obs"] and v["actions"]==r["actions"] and not r["forced"],"no fork")
        return
    t = o["t"]
    j = o[a] if override is None else override
    require(j in o["choices"] and r["obs"][t][0]==j,"action")
    require(r["forced"]==(None if a=="T" else [t,j]),"injection")
    require(v["obs"][:t]==r["obs"][:t] and v["actions"][:t]==r["actions"][:t],"prefix")
    b,w = v["actions"][t]
    a0,why = r["actions"][t]
    require(b[1:]==a0[1:] and a0[0]==(j if a=="T" else b[0]),"same candidate")
    if a=="T":
        require(why=="改测分歧格，原定格 "+str(b[0])+"。"+w,"original point")
        require(sum(z.startswith("改测") for x,z in r["actions"])==1,"only once")


def compare(x,y,tag):
    for key in ("us","cold"):
        x.pop(key)
        y.pop(key)
    require(x==y,"replay "+tag)


def run(group,replay=False):
    require(group in ("IV","TR"),"phase")
    seal("draw" if group=="IV" else "IV")
    rows = devices()
    with pool() as pool43:
        for m in MODES:
            for a in group:
                tag = m+"-"+a
                p = path(m,a)
                if p.exists() and not replay:
                    seal(tag)
                    continue
                ref = read(path(m,"V")) if group=="TR" else [None]*N
                jobs = [(d,m,a,schedule(d,v,a) if a=="R" else None) for d,v in zip(rows,ref)]
                results = list(pool43.map(entry,jobs,chunksize=2))
                if a=="V":
                    ref = read(path(m,"I"))
                for d,v,r in zip(rows,ref,results,strict=True):
                    if a=="V":
                        check(d,m,r,"I",v)
                        evidence(d,m,r)
                    elif group=="TR":
                        check(d,m,v,a,r)
                if replay:
                    for x,y in zip(results,read(p),strict=True):
                        compare(x,y,tag)
                else:
                    save(p,results)
                seal(tag,[p])
                print(tag,len(results),"errors",sum(bool(r["error"]) for r in results),flush=True)
    seal(group,[path(m,a) for m in MODES for a in group])


def forkfile(i):
    return HERE/"alternatives"/f"{i+1:03d}.json.gz"


def chunks():
    return range(0,N,CHUNK)


def forks(replay=False):
    seal("TR")
    rows,refs = devices(),read(path("X","V"))
    with pool() as pool43:
        for i in chunks():
            tag = "all-"+str(i+1)
            p = forkfile(i)
            if p.exists() and not replay:
                seal(tag)
                continue
            keys,jobs = [],[]
            for n in range(i,i+CHUNK):
                d,v = rows[n],refs[n]
                o = opportunity(d,v)
                if o and o["t"]+1<d["start"]+16:
                    for j in o["choices"]:
                        keys.append([n,j])
                        jobs.append((d,"X","R",[o["t"],j]))
            batch = []
            for (n,j),r in zip(keys,pool43.map(entry,jobs,chunksize=3),strict=True):
                check(rows[n],"X",refs[n],"R",r,j)
                batch.append([n,j,r])
            if replay:
                for (n,j,r),(k,b,s) in zip(batch,read(p),strict=True):
                    require((n,j)==(k,b),tag)
                    compare(r,s,tag)
            else:
                save(p,batch)
            seal(tag,[p])
            print(tag,len(batch),"errors",sum(bool(r["error"]) for n,j,r in batch),flush=True)
    seal("forks",[forkfile(i) for i in chunks()])


if __name__=="__main__":
    if sys.argv[1]=="forks":
        forks()
    else:
        run(sys.argv[1])
