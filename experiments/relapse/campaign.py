"""Frozen T5 interpreter and observation channel with new T7 branches."""
import argparse
import csv
import io
import random
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parent
T5=ROOT.parent/"timing"
DEV=ROOT.parents[1]/"runs/relapse"
REC=ROOT/"record"
sys.path.insert(0,str(T5))
import lab
from lab import Stream,check,digest,dump,load,write,world

ROLES={"B":"bay","C":"fir"}
KINDS=("stable","persist","recover","relapse","replace")
TAGS=("B0","B1","C0","C1")
OLD=[T5/"record/seeds.json",ROOT.parent/"reversion/record/seeds.json"]


def source(tag):
    if tag[1]=="0":
        return T5/"programs"/(tag[0]+".py")
    return ROOT/"programs"/(tag+".py")


def limits(seed):
    rng=random.Random(seed ^ 7127)
    start=rng.randint(13,32)
    middle=start+rng.randint(12,24)
    return start,middle,middle+rng.randint(10,20)


def inputs(seed,kind,dense=False):
    check(not dense,"only sparse")
    start,middle,last=limits(seed)
    for t,(x,error,seen) in enumerate(world.source(seed)[2],1):
        state="base"
        if t>=start and kind!="stable":
            state="K"
        if t>=middle:
            if kind=="recover" or (kind=="relapse" and t<last):
                state="base"
            elif kind=="replace":
                state="N"
        yield x,(world.outlet(x,state)+error)%4,seen,state


# Bind the new workpiece stream in this interpreter only, keeping T5 files frozen.
lab.source=source
lab.world=SimpleNamespace(inputs=inputs,outlet=world.outlet,LIMIT=4)
COLUMNS=("i","moves","requests","probes","alarms","status")


def now():
    return datetime.now(timezone.utc).isoformat()


def draw(n,extra=()):
    used=set(extra)
    for file in OLD:
        used.update(load(file)["items"])
    items=[]
    while len(items)<n:
        s=secrets.randbits(96)
        if s not in used:
            items.append(s)
            used.add(s)
    return items


def hashes(files):
    return {str(p.relative_to(ROOT.parents[1])):digest(p) for p in files}


def verify(name):
    data=load(REC/f"{name}.json")
    for key,h in data["files"].items():
        check(digest(ROOT.parents[1]/key)==h,key)
    return data


def start():
    files=[ROOT/"brief.md", ROOT/"protocol.md", Path(__file__).resolve(),
           T5/"public.md",T5/"lab.py",T5/"world.py",T5/"worker.py",lab.RUNTIME,
           source("B0"),source("C0"),*OLD]
    dump(REC/"lock.json",dict(time=now(),files=hashes(files)))
    kinds=list(KINDS[:3])*8
    secrets.SystemRandom().shuffle(kinds)
    dump(REC/"dev.json",dict(time=now(),items=draw(24),kinds=kinds))


def run_chunk(tag,batch):
    p=Stream(tag)
    try:
        return [dict(i=i,**p.run(seed,kind,False)) for i,seed,kind in batch]
    finally:
        p.close()


def serialize(cols,rows):
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=cols,lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def visible(records,dev):
    rows=[]
    for row,seed,kind in zip(records,dev["items"],dev["kinds"],strict=True):
        check(row["status"]=="ok","development failure")
        probes={int(a):b for a,b in (s.split(":") for s in row["probes"].split())}
        for t,(x,y,seen,_) in enumerate(inputs(seed,kind),1):
            z=probes.get(t,"")
            rows.append(dict(line=row["i"]+1,t=t,x="".join(map(str,x)),
                             action=row["moves"][t-1],probe=z[:4],
                             value=z[4:] if z else y if seen else "",
                             alarm=int(str(t) in row["alarms"].split())))
    return serialize(list(rows[0]),rows)


def pilot(create):
    dev=load(REC/"dev.json")
    for role,folder in ROLES.items():
        rows=run_chunk(role+"0",[(i,s,k) for i,(s,k) in enumerate(zip(dev["items"],dev["kinds"]))])
        data=visible(rows,dev)
        dest=REC/f"{role}-log.csv"
        if create:
            write(dest,data)
            for name,origin in handout(role).items():
                write(DEV/folder/name,origin.read_bytes())
        check(dest.read_bytes()==data,"log changed")


def handout(role):
    return {"brief.md":ROOT/"brief.md","contract.md":T5/"public.md",
            "base.py":source(role+"0"),"log.csv":REC/f"{role}-log.csv"}


def freeze():
    files=[REC/"dev.json"]
    for role,folder in ROLES.items():
        for name,origin in handout(role).items():
            check(digest(DEV/folder/name)==digest(origin),name)
        files.append(REC/f"{role}-log.csv")
        for name,dest in [("policy.py",source(role+"1")),("note.md",REC/f"{role}-note.md")]:
            write(dest,(DEV/folder/name).read_bytes())
            files.append(dest)
        p=source(role+"1")
        compile(p.read_bytes(),"<candidate>","exec")
        check(p.stat().st_size<=9000,"oversize")
    dump(REC/"freeze.json",dict(time=now(),files=hashes(files)))
    dump(REC/"test.json",dict(time=now(),items=draw(320,load(REC/"dev.json")["items"])))


def samples():
    lock=verify("lock")
    dev=load(REC/"dev.json")
    frozen=verify("freeze")
    test=load(REC/"test.json")
    check(lock["time"]<dev["time"]<frozen["time"]<test["time"],"invalid timeline")
    all_items=dev["items"]+test["items"]
    check(len(set(all_items))==len(all_items)==344 and len(test["items"])==320,"bad sample")
    check(all(not set(all_items)&set(load(p)["items"]) for p in OLD),"prior samples repeated")
    check(sorted(dev["kinds"])==sorted(list(KINDS[:3])*8),"pilot mix")
    return test["items"]


def run(create,jobs):
    items=samples()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        queues={(tag,kind):[] for tag in TAGS for kind in KINDS}
        for a in range(0,320,16):
            for (tag,kind),q in queues.items():
                batch=[(i,items[i],kind) for i in range(a,a+16)]
                q.append(pool.submit(run_chunk,tag,batch))
        for (tag,kind),q in queues.items():
            rows=[r for f in q for r in f.result()]
            path=REC/f"{tag}-{kind}.csv"
            data=serialize(COLUMNS,rows)
            if create:
                write(path,data)
            check(path.read_bytes()==data,path)
            print(tag,kind,len(rows),sum(r["status"]!="ok" for r in rows),"errors",flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=["start","collect","rerun"],nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args=cli.parse_args()
    if args.stage=="start":
        start()
    verify("lock")
    if args.stage!="collect":
        pilot(args.stage=="start")
    if args.stage=="collect":
        freeze()
    if args.stage!="start":
        run(args.stage=="collect",args.jobs)
