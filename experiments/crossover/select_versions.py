"""Blind selection per arm. No comparisons between arms are used in choosing a version."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,TASK,RECORD,GEN,check,load,files,seal,obj,sha
from start import ARMS,ASSIGN
from develop import decision,progress,budget,path
from evaluate import rows,source,brief,evaluate,passes

SHORT = ROOT/"shortlist.json"
FROZEN = ROOT/"freeze.json"
DELIVERY = ROOT/"delivery.json"


def last(a):
    return max(i for i in range(4) if decision(a,i).exists())


def route(v):
    return "code" if v=="base" else load(path(v[0],int(v[2:])))["route"]


def shortlist():
    doc = {}
    for a in ARMS:
        parent,stopped = progress(a,last(a))
        check(stopped,"still active "+a)
        doc[a] = list(dict.fromkeys(["base",a+"v0",parent]))
    return doc


def combine(groups):
    return list(dict.fromkeys(v for a in ARMS for v in groups[a]))


def select():
    screen = shortlist()
    selected,eligible = {},{}
    for a,versions in screen.items():
        elig = []
        for v in versions[1:]:
            ok = all(budget(v,g) and brief(rows(g,v))["standard"][0]>=brief(rows(g,"base"))["standard"][0]-1
                     for g in ("train","valid"))
            if ok and brief(rows("valid",v))["stress"][0]>=brief(rows("valid","base"))["stress"][0]+2:
                elig.append(v)
        def rank(v):
            d = brief(rows("valid",v))
            return d["stress"]+d["standard"]
        selected[a] = max(elig,key=rank,default="base")
        eligible[a] = elig
    blind = combine({a:["base",a+"v0",selected[a]] for a in ARMS})
    blind.extend([v+"_ablate" for v in blind if route(v)=="hybrid"])
    return dict(selected=selected,eligible=eligible,blind=blind,
                hashes={v:sha(source(v)) for v in blind})


def release():
    fixed = brief(rows("blind","base"))
    result = {}
    for a,v in select()["selected"].items():
        data = rows("blind",v)
        scores = brief(data)
        ok = (budget(v,"blind") and scores["stress"][0]>fixed["stress"][0] and
              scores["standard"][0]>=fixed["standard"][0]-9)
        result[a] = v if ok else "base"
    return result


def score():
    obj(SHORT,shortlist())
    seal("shortlist",[SHORT,ROOT/"select_versions.py"]+[source(v) for v in combine(shortlist())])
    evaluate("valid",combine(shortlist()))
    doc = select()
    obj(FROZEN,doc)
    seal("freeze",[FROZEN]+[source(v) for v in doc["blind"]])
    print("validation",[(v,brief(rows("valid",v))) for v in combine(shortlist())])
    print(doc)


if __name__=="__main__":
    score()
    if "--blind" in sys.argv:
        evaluate("blind",load(FROZEN)["blind"])
        result = release()
        obj(DELIVERY,result)
        seal("delivery",[DELIVERY]+[source(v) for v in result.values()])
        print("release",result)
        for v in select()["blind"]:
            print(v,brief(rows("blind",v)))
