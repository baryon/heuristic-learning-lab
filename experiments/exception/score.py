"""Exact comparison of the original certainty and three diagnostic schedules."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import HERE,check,load,dump,digest,traces
from mechanism import (SETTINGS,BUDGETS,POLICIES,FOCUS,read,update,probe,schedules,
                       compare,census,errors)


def follow(first,actual,choices):
    check(choices[0]=="0" and probe("0")==first["test"],"first")
    live = SETTINGS
    steps = []
    for x in choices:
        t = probe(x)
        y = read(t,actual)
        live = update(live,t,y)
        check(actual in live,"elimination")
        if not steps:
            check(y==first["answer"] and list(live)==first["live"],"first read")
        steps.append(dict(x=x,tape=t,answer=y,live=list(live)))
        if len(live)==1:
            break
    certain = len(live)==1
    pred = live[0] if certain else first["pred"]
    check(pred in live,"fallback")
    return pred,certain,steps


def grade(first,actual,choices):
    pred,certain,steps = follow(first,actual,choices)
    old = compare(FOCUS,actual,first["pred"])
    new = compare(FOCUS,actual,pred)
    return dict(cases=1,confirmed=int(certain),false_sure=int(certain and pred!=actual),
                cost=len(steps)*12,correct=sum(new),n=len(new),exact_errors=errors(actual,pred),
                wins=sum(b and not a for a,b in zip(old,new,strict=True)),
                losses=sum(a and not b for a,b in zip(old,new,strict=True)))


def total(rows):
    return {k:sum(v[k] for v in rows) for k in rows[0]}


def report():
    samples,orders = traces()
    original = {}
    for actual,row in samples.items():
        pred = row["pred"]
        original[actual] = dict(**row,uniform=sum(compare(orders,actual,pred)),
                                focus=sum(compare(FOCUS,actual,pred)),
                                exact_errors=errors(actual,pred),true_for_all=actual==pred)
    groups = {}
    for b in BUDGETS:
        for policy in POLICIES:
            data = {}
            for actual,row in samples.items():
                data[actual] = total([grade(row,actual,x) for x in schedules(policy,b//12)])
            data["total"] = total(list(data.values()))
            groups[f"{b}-{policy}"] = data
    return dict(original=original,results=groups)


def manifest():
    return {str(p.relative_to(HERE)):digest(p) for p in sorted(HERE.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    archive,summary = HERE/"archive.json",HERE/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(archive)==manifest(),"archive")
    data = report()
    data["census"] = census()
    if create:
        dump(summary,data)
        dump(archive,manifest())
    check(load(summary)==data,"summary")
    for name,g in data["results"].items():
        x = g["total"]
        print(name,"confirmed",x["confirmed"],"/",x["cases"],"mean steps",
              round(x["cost"]/x["cases"],3),"focus",x["correct"],"/",x["n"])
