"""Capture paired traces from the frozen T5 controllers and compare on replay."""
import argparse
import csv
import hashlib
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REC = ROOT/"record"
T5 = ROOT.parent/"timing"
sys.path.insert(0,str(T5))
from lab import Stream, check, digest, load, write, world

SETTINGS = ("return","known")
TAGS = ("B","C")
LEVELS = ("sparse","full")


def seeds():
    lock, fresh = load(REC/"lock.json"),load(REC/"seeds.json")
    for name, value in lock["files"].items():
        check(digest(ROOT/name)==value,name)
    old = load(T5/"record/seeds.json")["items"]
    values = fresh["items"]
    check(lock["time"] < fresh["time"], "sample order")
    check(len(set(values))==len(values)==512 and not set(old)&set(values),"repeated seed")
    return values


def raw_file(tag,level,kind):
    return REC/f"{tag}-{level}-{kind}.csv"


def chunk(tag, level, kind, batch):
    p=Stream(tag)
    try:
        return [dict(index=i,**p.run(seed,kind,level=="full")) for i,seed in batch]
    finally:
        p.close()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--create",action="store_true")
    cli.add_argument("--jobs",type=int,default=8)
    args=cli.parse_args()
    items=list(enumerate(seeds()))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs={(tag,level,kind):[] for tag in TAGS for level in LEVELS for kind in SETTINGS}
        for start in range(0,len(items),32):
            for key,queue in jobs.items():
                queue.append(pool.submit(chunk,*key,items[start:start+32]))
        for key,queue in jobs.items():
            data=[r for job in queue for r in job.result()]
            out=io.StringIO()
            w=csv.DictWriter(out,fieldnames=data[0],lineterminator="\n")
            w.writeheader()
            w.writerows(data)
            f=raw_file(*key)
            payload=out.getvalue().encode()
            if args.create:
                write(f,payload)
            check(f.read_bytes()==payload, f.name)
            print(f.name,len(data),sum(r["status"]!="ok" for r in data),"errors",flush=True)
    seeds()


if __name__=="__main__":
    main()
