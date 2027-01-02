"""Derive T49 diagnostic timing, intervention use, paired net gains and sensitivity."""
from collections import Counter
from itertools import product
from math import ceil
from pathlib import Path
from statistics import mean,stdev
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab49 as lab
from lab49 import read,load,KEYS
import evaluate
import verify49


def inspection(m,n,stage,changed,calls):
    j=calls[-1]["journal"]
    runs=[r for r in j["runs"] if r["stage"]==stage]
    events=[e for e in j["events"] if e["stage"]==stage]
    end,=[e for e in events if e["op"]=="close"]
    evidence=[]
    tests=[]
    origin=None
    seen=0
    alarm=None
    for index,call in enumerate(calls):
        if "error" in call or "request" not in call:
            continue
        e=call["journal"]["events"][-1]
        new_stage=call["journal"]["stage"]
        if new_stage==stage and e["op"]!="ask":
            origin=call["received"]
        if e["stage"]==stage and e["belief"]=="changed" and alarm is None:
            alarm=dict(seen=e["seen"],call=index,seconds=call["received"]-origin)
        if new_stage!=stage or not e["added"]:
            continue
        batch=call["journal"]["runs"][-e["added"]:]
        seen+=len(batch)
        for r,cost in zip(batch,call["costs"],strict=True):
            t=lab.discrepancy(m,r)
            if not changed:
                assert t is None
            edit="source" in r
            source=j["runs"][r["source"]] if edit else None
            info=dict(id=r["id"],number=len(tests)+1,visible_after=seen,call=index,
                      first_difference=t,field_us=cost["wall_us"],steps=len(r["steps"]),
                      edit=edit,won=r["status"]=="won",seconds=call["end"]-origin)
            if edit:
                info.update(source_difference=lab.discrepancy(m,source),
                            source_won=source["status"]=="won")
            if t is not None:
                evidence.append(info)
            tests.append(info)
    assert seen==len(runs)==end["seen"]
    edits=[r for r in tests if r["edit"]]
    return dict(stage=stage,tests=tests,ordinary=len(tests)-len(edits),edits=len(edits),
                wins=sum(r["won"] for r in tests),
                rescued=sum(r["won"] and not r["source_won"] for r in edits),
                regressed=sum(not r["won"] and r["source_won"] for r in edits),
                newly_visible=sum(r["first_difference"] is not None and r["source_difference"] is None for r in edits),
                first_evidence=evidence[0] if evidence else None,alarm=alarm,final=end["belief"],
                visible=len(evidence),field_us=sum(r["field_us"] for r in tests))


def development(k,n,cfg):
    m=lab.module(k)
    calls=verify49.entries(n)
    versions={}
    for i,c in enumerate(calls):
        if "policy.py" in c["work"]:
            versions.setdefault(lab.digest(c["work"]["policy.py"]),i)
    shifted=cfg["change"][k]
    return dict(id=n,calls=len(calls),seconds=calls[-1]["end"]-calls[0]["time"],
                guest_seconds=sum(c["received"]-c["time"] for c in calls if "received" in c),
                exceptions=[i for i,c in enumerate(calls) if "error" in c or "Traceback" in c.get("log","")],
                snapshots=versions,bytes=lab.policy(k,n).stat().st_size,
                old=inspection(m,n,3-shifted,False,calls),change=inspection(m,n,shifted,True,calls))


def review(rows,n):
    out=evaluate.count(rows,n)
    results=[v["runs"][n] for v in rows]
    times=sorted(t for r in results for t in r["step_us"])
    out.update(wall_us=sum(r["wall_us"] for r in results),steps=len(times),step_us=sum(times),
               p95_us=times[ceil(.95*len(times))-1] if times else None,max_us=max(times,default=None),
               gains=[],losses=[])
    for r in rows:
        base=r["runs"]["V0"]["row"]["status"]=="won"
        win=r["runs"][n]["row"]["status"]=="won"
        if base!=win:
            out["gains" if win else "losses"].append(r["p"])
    assert out["gain"]==len(out["gains"]) and out["loss"]==len(out["losses"])
    return out


def test(k):
    cfg=read(HERE/"assignment.json")
    choices=read(HERE/"selected.json")["choices"]
    rows=load(HERE/f"test/{k}.json.gz")
    bound=load(HERE/f"joint/{k}.json.gz")
    info=dict(joint={f:v for f,v in bound.items() if f!="rows"})
    for a in ["V0","B","C"]:
        n="V0" if a=="V0" else next(n for n,v in cfg["arms"].items() if v==a and n[0]==k)
        chosen="V0" if a=="V0" else choices[n]["selected"]
        data=dict(id=n,selected=chosen)
        for group in ("old","change","both"):
            items=[r for r in rows if group=="both" or r["changed"]==(group=="change")]
            data[group]=review(items,n)
        data["joint_win"]=sum(all(r["wins"][n]) for r in bound["rows"])
        data["recommend"]=bool(n==chosen and n!="V0" and data["change"]["net"]>0
                               and not data["both"]["loss"] and not data["both"]["errors"])
        if n!="V0":
            data.update(development=development(k,n,cfg),validation=choices[n])
        info[a]=data
    for v in info["V0"],info["B"],info["C"]:
        assert v["joint_win"]<=info["joint"]["joint"]
        if not v["old"]["loss"]:
            assert v["change"]["won"]<=info["joint"]["old_preserved_upper"]
    return info


def effects(tasks,group,rollback):
    d={}
    totals={}
    for arm in "BC":
        total=Counter()
        for k,t in tasks.items():
            s=t[arm]
            z=t["V0"] if rollback and s["selected"]=="V0" else s
            total.update({f:z[group][f] for f in ("n","possible","base","won","gain","loss","net")})
            d.setdefault(k,{})[arm]=z[group]["net"]/z[group]["n"]
        totals[arm]=dict(total)
    delta={k:v["C"]-v["B"] for k,v in d.items()}
    result=paired(delta)
    result.update(totals=totals,rates=d)
    return result


def paired(d):
    values=list(d.values())
    macro=mean(values)
    sd=stdev(values)
    null=sorted(mean(v*s for v,s in zip(values,sign)) for sign in product([-1,1],repeat=len(values)))
    return dict(delta=d,macro=macro,leave_out={k:mean(x for j,x in d.items() if j!=k) for k in d},
                sd=sd,normal_n=ceil((2.802*sd/.1)**2) if sd else None,
                null=null,p=sum(abs(x)>=abs(macro)-1e-12 for x in null)/len(null))


def calculate():
    tasks={k:test(k) for k in KEYS}
    return dict(tasks=tasks,**{mode:{g:effects(tasks,g,mode=="selected") for g in ("change","old","both")}
                              for mode in ("candidate","selected")})


if __name__=="__main__":
    data=calculate()
    path=HERE/"stats.json"
    if "--write" in sys.argv:
        with path.open("x") as f:
            import json
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
    assert read(path)==data
    for k,t in data["tasks"].items():
        print(k,[(a,t[a]["id"],t[a]["selected"],t[a]["old"]["net"],t[a]["change"]["net"])
                 for a in "BC"])
    for mode in ("candidate","selected"):
        print(mode,data[mode]["change"])
