"""Supplemental four-slot schedule. Independent of the primary comparisons."""
import argparse
import csv
import io
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import ROOT, REC, ROLES, COLS, Stream, check, dump, load, locked, tasks, times, world, write
from score import metrics, trial

PLAN = (19,38,58,77)


def target(tag,kind,dense):
    return REC/f"four-{tag}-{'full' if dense else 'sparse'}-{kind}.csv"


def replay(tag,kind,dense,seeds,create):
    path=target(tag,kind,dense)
    output=io.StringIO()
    w=csv.DictWriter(output,fieldnames=COLS,lineterminator="\n")
    w.writeheader()
    p=Stream(tag)
    try:
        for i,seed in enumerate(seeds):
            row=p.run(seed,kind,dense,PLAN)
            w.writerow(dict(pair=i//2,side=i%2,mode="four",**row))
    finally:
        p.close()
    payload=output.getvalue().encode()
    if create:
        write(path,payload)
    check(path.read_bytes()==payload,"four changed")
    print(path.name,"OK",flush=True)


def summarize(seeds):
    results={}
    for tag in ROLES:
        for dense in (True,False):
            d=results[tag+("_full" if dense else "_sparse")]={}
            total=[]
            for kind in world.KINDS:
                records=[]
                with target(tag,kind,dense).open(newline="") as f:
                    for i,(r,seed) in enumerate(zip(csv.DictReader(f),seeds,strict=True)):
                        check((int(r["pair"]),int(r["side"]),r["mode"])==(i//2,i%2,"four"),"row mismatch")
                        check(r["status"]!="ok" or times(r["probes"])==PLAN,"wrong slots")
                        first,end,_=world.source(seed)
                        records.append(trial(r,list(world.inputs(seed,kind,dense)),first,end,kind))
                d[kind]=metrics(records)
                total.extend(records)
            d["overall"]=metrics(total)
    return results


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=8)
    cli.add_argument("--create",action="store_true")
    cli.add_argument("--rerun",action="store_true")
    opts=cli.parse_args()
    seeds=locked()
    if opts.create or opts.rerun:
        with ThreadPoolExecutor(max_workers=opts.jobs) as pool:
            futures=[pool.submit(replay,*task,seeds,opts.create) for task in tasks()]
            for future in futures:
                future.result()
    result=summarize(seeds)
    if opts.create:
        dump(ROOT/"four.json",result)
    check(load(ROOT/"four.json")==result,"four summary mismatch")
    for k,r in result.items():
        print(k,r["overall"]["score"],r["overall"]["errors"],"errors")
