"""Freeze validation inputs and exactly one blind choice before the final draw."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import ROOT,REPO,policy,files,save,receipt,check,load,run,rows,brief,sha
from revise import progress,passes
from metrics import compare_runs
from build import keep

SHORT = ROOT/"shortlist.json"
FREEZE = ROOT/"freeze.json"
DELIVERY = ROOT/"delivery.json"


def shortlist():
    parent,done = progress(5)
    check(done and parent=="v3","development incomplete")
    return ["g0","v0",parent]


def ablation():
    # V0 with its value model removed is exactly G0. Apply the same V3 patch
    # to that source to isolate the value model from the terminal planner.
    from v3.create import transform
    check(transform(policy("v2").read_text())==policy("v3").read_text(),"V3 composition")
    return transform(policy("g0").read_text())


def selection():
    elig = []
    results = {}
    for name in shortlist():
        v = rows("valid",name)
        score = brief(v)
        results[name] = score
        if name=="g0":
            continue
        ok = all(passes(rows(g,name)) and
                 brief(rows(g,name))["standard"][0]>=brief(rows(g,"g0"))["standard"][0]-1
                 for g in ("train","valid"))
        ok &= policy(name).stat().st_size+50000<=524288
        if ok and score["stress"][0]>=results["g0"]["stress"][0]+2:
            elig.append(name)
    chosen = max(elig,key=lambda v:results[v]["stress"]+results[v]["standard"],default="g0")
    arms = ["g0","v0"]+(["v3","rules"] if chosen=="v3" else [])
    return dict(selected=chosen,eligible=elig,validation=results,blind=arms,
                sources={v:sha(policy(v)) for v in arms})


def deliver():
    info = load(FREEZE)
    v = info["selected"]
    d = rows("blind",v)
    change = compare_runs(rows("blind","g0"),d)
    good = passes(d) and change["stress"]["net"]>0 and change["standard"]["pp"]>=-3
    return dict(selected=v,release=v if good else "g0",blind_vs_g0=change)


def record(name,p,doc,paths):
    if not p.exists():
        save(p,doc)
    check(load(p)==doc,name)
    receipt(name,[p,*paths])


def choose():
    keep(policy("rules"),ablation())
    receipt("rules",[policy("rules")])
    extras = [ROOT/n for n in ("choose.py","metrics.py","revise.py","test_masks.py")]
    extras += [p for p in files(ROOT) if p.name in ("review.md","create.py")]
    record("shortlist",SHORT,shortlist(),extras+[policy(v) for v in shortlist()])
    run("valid",shortlist())
    doc = selection()
    record("freeze",FREEZE,doc,[policy(v) for v in doc["blind"]])
    print(doc,flush=True)


if __name__=="__main__":
    choose()
    if "--blind" in sys.argv:
        run("blind",load(FREEZE)["blind"])
        doc = deliver()
        record("delivery",DELIVERY,doc,[policy(doc["release"])])
        print(doc)
