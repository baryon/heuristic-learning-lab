"""Run and rerun the four T15 treatments, retaining all predictions."""
import argparse
import ast
import csv
import gzip
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup import REC, ROLES, write, check, seeds, skill
from world import TOOLS, KINDS, observe, sample

MODES = ("active","random","logs","bank")
OLD = "CABDEFG"
FIELDS = ("i","kind","mode","tape","slots","test","answers","novel","status","predictions")


def valid(t,n):
    return isinstance(t,str) and len(t)==n and set(t)<=set(TOOLS)


@lru_cache(None)
def program(r):
    ns = {"__name__":r}
    for p in (skill(r),REC/r/"induce.py"):
        code = p.read_bytes()
        tree = ast.parse(code)
        check(len(code)<=18000 and not any(isinstance(x,(ast.Import,ast.ImportFrom))
                                           for x in ast.walk(tree)),p)
        exec(compile(tree,str(p),"exec"),ns)
        if p==skill(r):
            original = ns["predict"]
    check(ns["predict"] is original,"old code overwritten")
    return original,ns["probe"],ns["fit"]


def bank(predict,tape,slots,test,answers):
    truth = slots+answers
    def correct(u):
        y = predict(u,tape)+predict(u,test)
        return sum(a==b for a,b in zip(y,truth,strict=True))
    best = max(OLD,key=correct)
    return correct(best)<len(truth),lambda t:predict(best,t)


def predictions(fn,orders):
    result = []
    checked = set()
    for t in orders:
        y = fn(t)
        check(valid(y,len(t)),"invalid prediction")
        for j in range(1,len(t)):
            p = t[:j]
            if (p,y[:j]) not in checked:
                check(fn(p)==y[:j],"prefix")
                checked.add((p,y[:j]))
        result.append(y)
    return "".join(result)


def experiment(i,r,seed):
    tape,random_t,orders = sample(seed)
    old,probe,fit = program(r)
    for k in KINDS:
        slots = observe(tape,k)
        try:
            active = probe(tape,slots)
            check(valid(active,8),"probe")
        except Exception:
            active = ""
        for mode,test in zip(MODES,(active,random_t,"",active),strict=True):
            answers = observe(test,k)
            try:
                check(mode=="logs" or valid(test,8),"probe")
                args = tape,slots,test,answers
                novel,fn = bank(old,*args) if mode=="bank" else fit(*args)
                check(type(novel) is bool,"novel")
                y = predictions(fn,orders)
                status = "ok"
            except Exception as e:
                status,novel,y = type(e).__name__+" "+str(e)[:80],False,""
            yield (i,k,mode,tape,slots,test,answers,int(novel),status,y)


def batch(args):
    i,r,seed = args
    return list(experiment(i,r,seed))


def path(r):
    return REC/(r+".csv.gz")


def run(create,jobs):
    items = seeds()
    with ProcessPoolExecutor(max_workers=jobs) as executor:
        for r in ROLES:
            buf = io.StringIO()
            writer = csv.writer(buf,lineterminator="\n")
            writer.writerow(FIELDS)
            errors = 0
            for result in executor.map(batch,[(i,r,seed) for i,seed in enumerate(items)]):
                errors += sum(row[-2]!="ok" for row in result)
                writer.writerows(result)
            raw = buf.getvalue().encode()
            if create:
                write(path(r),gzip.compress(raw,mtime=0))
            check(gzip.decompress(path(r).read_bytes())==raw,r)
            print(r,len(items)*len(KINDS)*len(MODES),"deployments",errors,"errors",flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=("collect","rerun"),nargs="?",default="rerun")
    cli.add_argument("--jobs",type=int,default=8)
    opt = cli.parse_args()
    run(opt.stage=="collect",opt.jobs)
