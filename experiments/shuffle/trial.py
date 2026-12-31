"""T16 matched versus shuffled allocation. Author code is frozen at T15."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
from pathlib import Path
from random import Random
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parent
REC = ROOT/"record"
T15 = ROOT.parent/"unlabeled"
sys.path.insert(0,str(T15))
from run import program,valid,predictions,path
from setup import ROLES,check,load,dump,write,digest,skill,seeds as previous
from world import TOOLS, KINDS, HIDDEN, KNOWN, observe

N = 128
SIZE = 32
GROUPS = ("matched","shuffled","fixed","random")
KEYS = ("block","kind","mode","tape","slots","test","answers","novel","prediction")


def fixed(r):
    with gzip.open(path(r),"rt") as f:
        counts = Counter(row["test"] for row in csv.DictReader(f) if row["mode"]=="active")
    check(sum(counts.values())==128*len(KINDS),r)
    return min(counts,key=lambda t:(-counts[t],t))


def inputs():
    previous()
    files = [ROOT/"protocol.md",ROOT/"trial.py",T15/"setup.py",T15/"run.py",T15/"world.py"]
    for r in ROLES:
        files.extend((T15/"record"/r/"induce.py",skill(r),path(r)))
    return {str(p.relative_to(ROOT.parent)):digest(p) for p in files}


def start():
    dump(REC/"lock.json",dict(time=time.time_ns(),files=inputs(),fixed={r:fixed(r) for r in ROLES}))
    dump(REC/"seeds.json",dict(time=time.time_ns(),values=[secrets.randbits(63) for _ in range(N)]))


def config():
    lock,seed = load(REC/"lock.json"),load(REC/"seeds.json")
    check(lock["time"]<seed["time"] and lock["files"]==inputs(),"lock")
    check(len(set(seed["values"]))==len(seed["values"])==N,"seeds")
    check(not set(seed["values"]).intersection(previous()),"shared seed")
    check(all(fixed(r)==lock["fixed"][r] for r in ROLES),"fixed")
    return seed["values"],lock["fixed"]


def sample(seed):
    rng = Random(seed)
    def draw(n):
        return "".join(rng.choices(TOOLS,k=n))
    units = [(draw(7),[draw(12) for _ in range(SIZE)],draw(8)) for _ in KINDS]
    assignment = list(range(len(KINDS)))
    rng.shuffle(assignment)
    return units,assignment


def block(args):
    r,common,i,seed = args
    units,order = sample(seed)
    _,choose,fit = program(r)
    selected = [choose(t,observe(t,k)) for (t,_,_),k in zip(units,KINDS,strict=True)]
    check(all(valid(q,8) for q in selected),"probe")
    records = []
    for j,(tape,orders,rnd) in enumerate(units):
        k = KINDS[j]
        slots = observe(tape,k)
        for m,q in zip(GROUPS,(selected[j],selected[order[j]],common,rnd),strict=True):
            y = observe(q,k)
            alarm,fn = fit(tape,slots,q,y)
            check(type(alarm) is bool,"report")
            records.append((i,k,m,tape,slots,q,y,int(alarm),predictions(fn,orders)))
    return records


def record(r):
    return REC/(r+".csv.gz")


def run(create,jobs):
    items,common = config()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for r in ROLES:
            out = io.StringIO()
            writer = csv.writer(out,lineterminator="\n")
            writer.writerow(KEYS)
            for batch in pool.map(block,[(r,common[r],i,seed) for i,seed in enumerate(items)]):
                writer.writerows(batch)
            raw = out.getvalue().encode()
            if create:
                write(record(r),gzip.compress(raw,mtime=0))
            check(raw==gzip.decompress(record(r).read_bytes()),r)
            print(r,common[r],N*len(KINDS)*len(GROUPS),"records verified",flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=["collect","rerun"],nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    args = cli.parse_args()
    if args.stage=="collect":
        start()
    run(args.stage=="collect",args.jobs)
