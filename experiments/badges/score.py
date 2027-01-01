"""Distinguish improved detection from correct advice in both risk groups."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from relabel import (ROOT,PRIOR,ROLES,ARMS,N,KINDS,HIGH,LOW,WIDTH,LENGTH,check,
                     machines,records,seeds,digest,dump,load)

spec = spec_from_file_location("drift_score",PRIOR/"score.py")
drift = module_from_spec(spec)
spec.loader.exec_module(drift)
base = drift.base


def windows(a):
    return dict(before=(a-1-WIDTH,a-1),after=(a-1,a-1+WIDTH),
                last=(LENGTH-WIDTH,LENGTH),full=(0,LENGTH))


def summary(t,path,lo,hi):
    fields = {"n":1}
    qualified = []
    for code,rate,want in (("high",HIGH,"1"),("low",LOW,"0")):
        at = [j for j in range(lo,hi) if path[j][3]==rate]
        correct = sum(t["advice"][j]==want for j in at)
        qualified.append(bool(at) and correct*4>=len(at)*3)
        fields[code+"_n"] = len(at)
        fields[code+"_correct"] = correct
        for name in ("hit","old","advice","test_old","errors"):
            fields[code+"_"+name] = (sum(t["hit"][j]=="?" for j in at) if name=="errors"
                                     else sum(t[name][j]=="1" for j in at))
    a,b = qualified
    fields.update(hit=fields["high_hit"]+fields["low_hit"],both=int(a and b),
                  high_only=int(a and not b),low_only=int(b and not a),neither=int(not a and not b))
    return fields


def block(seed,row):
    a,hot,paths = machines(seed)
    w = windows(a)
    n = a-1
    check(len(row)==len(KINDS)*len(ARMS)*len(ROLES),"complete")
    physical = [(v[0],v[2],v[3]) for v in paths["swap"]]
    check(all([(v[0],v[2],v[3]) for v in p]==physical for p in paths.values()),"identity")
    check(paths["stable"][:n]==paths["swap"][:n] and paths["late"][:n]==paths["noise"][:n]
          and paths["late"][n:]==paths["swap"][n:],"mark coupling")
    refs = drift.refs(paths["swap"])
    out = {"refs-"+s:{k:v.count("1",lo,hi) for k,v in refs.items()} for s,(lo,hi) in w.items()}
    for r in ROLES:
        for arm in ARMS:
            def key(k):
                return f"{r}-{k}-{arm}"
            for u,v in (("stable","swap"),("late","noise")):
                check(drift.prefix(row[key(u)],n)==drift.prefix(row[key(v)],n),"nonanticipation")
            for k,path in paths.items():
                t = drift.trace(row[key(k)],path,arm)
                for stage,(lo,hi) in w.items():
                    f = summary(t,path,lo,hi)
                    check(f["hit"]==t["hit"].count("1",lo,hi),"count")
                    out[key(k)+"-"+stage] = f
                before = out[key(k)+"-before"]["both"]
                for stage in ("after","last"):
                    f = out[key(k)+"-"+stage]
                    f["both_before"] = before*f["both"]
    return out


def report():
    blocks = [block(s,v) for s,v in zip(seeds(),records(),strict=True)]
    totals = {k:base.total([b[k] for b in blocks]) for k in blocks[0]}
    pairs = {}
    for r in ROLES:
        for stage in windows(245):
            def hits(b,k):
                return b[f"{r}-{k}-{stage}"]["hit"]
            for ref in ("noise-auto","stable-auto","late-auto","swap-usual"):
                delta = [hits(b,"swap-auto")-hits(b,ref) for b in blocks]
                pairs[f"{r}-{stage}-{ref}"] = base.interval(delta,2801)
    return dict(n=N,main={r:pairs[f"{r}-last-noise-auto"] for r in ROLES},pairs=pairs,totals=totals)


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    archive,summary_file = ROOT/"archive.json",ROOT/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(archive)==manifest(),"archive")
    result = report()
    if create:
        dump(summary_file,result)
        dump(archive,manifest())
    check(load(summary_file)==result,"summary")
    print(result["main"])
