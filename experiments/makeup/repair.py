"""Test two ways to make up a displaced inspection on T24 calendars."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
R = ROOT/"record"
PRIOR = ROOT.parent/"handoff"
sys.path.insert(0,str(PRIOR))
from shift import (ROLES,streams,intervene,check,digest,load,write,dump,DAYS,
                   truth,read,inputs,targeted,PREV,WINDOW,seeds as prior_seeds)
from intervene import program,encode,BUDGET,valid,STATES
from world import TOOLS

N = 200
ARMS = ("plan","focus","once","roll")
GROUPS = ("direct","later","again","clear")


def deps():
    return {"handoff":digest(PRIOR/"archive.json"),"protocol.md":digest(ROOT/"protocol.md"),
            "repair.py":digest(ROOT/"repair.py")}


def seeds(create=False):
    history = inputs()
    old = prior_seeds()
    check(all(digest(PRIOR/p)==d for p,d in load(PRIOR/"archive.json").items()),"T25")
    if create:
        dump(R/"lock.json",dict(time=time.time_ns(),files=deps()))
        dump(R/"seeds.json",dict(time=time.time_ns(),seeds=[secrets.randbits(63) for _ in range(N)]))
    lock = load(R/"lock.json")
    d = load(R/"seeds.json")
    ss = d["seeds"]
    check(lock["files"]==deps() and lock["time"]<d["time"],"lock")
    check(len(ss)==len(set(ss))==N and not set(ss).intersection(history["prior"]+history["fresh"]+old),"draw")
    return ss


def cases(seed):
    orders,scenarios = streams(seed)
    first = scenarios["again"][0]
    _,end,old = first
    check(end+20+WINDOW<=DAYS+1,"window")
    out = {"clear":[first],"again":[first,(end+20,DAYS+1,old)]}
    for name,gap in (("direct",0),("later",20)):
        for x in TOOLS.replace(old,""):
            out[name+x] = [first,(end+gap,DAYS+1,x)]
    return orders,out


def action(arm,planned,current,pending):
    """Return the actual tape and next pending pair (deferred tape, cleared tool)."""
    if not planned:
        return "",pending
    if current:
        return targeted(current),None
    if pending is None:
        return planned,None
    owed,cleared = pending
    # In roll, consume the next appointment for the cleared tool, or coalesce
    # identical appointments. Only today's plan is available.
    if arm=="roll" and planned[0]!=cleared and planned!=owed:
        return owed,(planned,cleared)
    return owed,None


def run_policy(role,arm,orders,events,calendar):
    ns = {"__name__":"monitor"}
    exec(program(role),ns)
    remaining = BUDGET
    memory = encode(ns["start"](DAYS,remaining))
    pending = None
    states,checks,miss = "",{},[]
    current = ""
    for day,t in enumerate(orders,1):
        actual = truth(events,day)
        y = read(t,actual)
        if read(t,current)!=y:
            miss.append(day)
        planned = calendar.get(str(day),[""])[0]
        q,pending = action(arm,planned,current,pending)
        check(not q or (valid(q) and remaining>0),"budget")
        a = read(q,actual)
        prev = current
        m,current = ns["update"](json.loads(memory),day,remaining,t,y,q,a)
        memory = encode(m)
        check(current in STATES,"state")
        if current:
            pending = None
        elif prev and q and q!=planned and a==read(q,""):
            pending = (planned,prev)
        if q:
            remaining -= 1
            checks[str(day)] = [q,a]
        states += current or "-"
    check(remaining==0,"unused")
    return dict(states=states,checks=checks,miss=miss,error="")


def run_one(seed):
    orders,conditions = cases(seed)
    rows = {}
    for r in ROLES:
        calendar = intervene(r,"plan",orders,[])["checks"]
        check(all(q==targeted(q[0]) for q,_ in calendar.values()),"target")
        for name,events in conditions.items():
            for arm in ARMS:
                if arm in ("plan","focus"):
                    d = intervene(r,arm,orders,events)
                else:
                    d = run_policy(r,arm,orders,events,calendar)
                check(not d["error"] and list(d["checks"])==list(calendar),"calendar")
                if arm=="plan":
                    check(all(d["checks"][k][0]==q for k,(q,_) in calendar.items()),"plan")
                rows[f"{r}-{name}-{arm}"] = d
    return rows


def records(create=None):
    f = R/"streams.json.gz"
    p = R/"receipt.json"
    if create is not None:
        write(f,gzip.compress(json.dumps(create,separators=(",",":")).encode(),mtime=0))
        dump(p,dict(time=time.time_ns(),hash=digest(f)))
    v = load(p)
    check(digest(f)==v["hash"] and v["time"]>load(R/"seeds.json")["time"],"receipt")
    return json.loads(gzip.decompress(f.read_bytes()))


def run(jobs,create):
    ss = seeds(create)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_one,ss))
    check(records(rows if create else None)==rows,"replay")
    print(len(rows),"matched blocks",sum(map(len,rows)),"streams")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["collect","rerun"],default="rerun",nargs="?")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    run(args.jobs,args.action=="collect")
