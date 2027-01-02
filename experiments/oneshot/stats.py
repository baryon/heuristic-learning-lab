"""T48 predeclared estimands. No scoring code is imported by developers or interventions."""
from collections import Counter
from itertools import product
from math import ceil
from pathlib import Path
from statistics import mean, stdev
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab
import oracle
from lab import read, KEYS


def divergence(r):
    for v in r["neighbors"]:
        if v["row"]["status"]=="won":
            for i,(x,y) in enumerate(zip(r["main"]["tape"],v["tape"])):
                if x[1]!=y[1]:
                    return "different",[i,y[1]]
            return "same",r["fallback"]
    return "absent",r["fallback"]


def trials():
    preds=read(HERE/"predictions.json")
    for k in KEYS:
        for r,y in zip(lab.failures(k),oracle.labels(k),strict=True):
            i=r["id"]
            assert i==y["id"]
            group,expected=divergence(r)
            pairs=y["winners"]
            chance=len(pairs)/len(y["branches"])
            row=dict(id=i,group=group,minimum=y["minimum"],solvable=y["solvable"],
                     R=chance,possible=len(pairs),branches=len(y["branches"]))
            for a,v in preds[i].items():
                err=v.get("error")
                out={} if err else read(HERE/f"results/{i}-{a}.json")
                err=err or out.get("error")
                result=out.get("run",{})
                ok=result.get("status")=="won"
                c={} if "error" in v else v["choice"]
                guess=[c.get("t"),c.get("u")]
                if a=="D":
                    assert expected==guess
                if not err:
                    assert ok==(guess in pairs)
                row[a]=dict(pair=guess,hit=any(t==guess[0] for t,u in pairs),won=ok,error=err,
                            forecast=c.get("solvable"),prob=c.get("prob"),latency_us=v.get("decision_us"),
                            cold_us=v["wall_us"],play_us=result.get("wall_us"),steps=len(result.get("actual",[])))
            row["D_expected"]=int(row["D"]["won"]) if group=="different" else chance
            yield row


def describe(rows,a):
    active=[r for r in rows if r[a]["prob"] is not None]
    sol=[r for r in rows if r["solvable"]]
    valid=[r[a] for r in active]
    def wins(group):
        return sum(r[a]["won"] for r in group)
    def mean_or_null(nums):
        return mean(nums) if nums else None
    def calibration(group):
        return dict(n=len(group),predicted=mean_or_null([v["prob"] for v in group]),
                    observed=mean_or_null([int(v["won"]) for v in group]))
    calls=[v["latency_us"] for v in valid if v["latency_us"] is not None]
    return dict(won=wins(rows),hit=sum(r[a]["hit"] for r in rows),
                false_positive=sum(not r["solvable"] and r[a]["forecast"] is True for r in rows),
                false_negative=sum(r[a]["forecast"] is False for r in sol),
                errors=[r["id"] for r in rows if r[a]["error"]],
                brier=mean_or_null([(v["prob"]-v["won"])**2 for v in valid]),
                calibration=calibration(valid),
                bins=[calibration([v for v in valid if min(3,int(v["prob"]*4))==i]) for i in range(4)],
                decision_us=sum(calls),peak_us=max(calls,default=None),
                cold_us=sum(r[a]["cold_us"] for r in rows),play_us=sum(r[a]["play_us"] or 0 for r in rows),
                steps=sum(r[a]["steps"] for r in rows))


def counts(rows):
    sol=[r for r in rows if r["solvable"]]
    one=[r for r in rows if r["minimum"]==1]
    return dict(n=len(rows),solvable=len(sol),one=len(one),
                minimum=dict(Counter(str(r["minimum"]) for r in rows)),
                R=sum(r["R"] for r in rows),D_expected=sum(r["D_expected"] for r in rows),
                **{a:describe(rows,a) for a in "BCD"})


def analysis(rows):
    out=counts(rows)
    out["control"]={g:counts([r for r in rows if r["group"]==g])
                    for g in ("different","same","absent")}
    out["pairs"]={}
    for a,b in ("CD","CB","BD"):
        paired=Counter(str(int(r[a]["won"]))+str(int(r[b]["won"])) for r in rows if r["solvable"])
        out["pairs"][a+b]={s:paired[s] for s in ("11","10","01","00")}
    return out


def compare(d):
    values=list(d.values())
    x=mean(values)
    sd=stdev(values)
    boot=sorted(mean(v) for v in product(values,repeat=len(d)))
    # Inverse empirical CDF at 2.5 and 97.5 percent, no interpolation.
    return dict(delta=d,macro=x,sd=sd,leave_out={k:mean(v for j,v in d.items() if j!=k) for k in d},
                bootstrap=boot,interval=[boot[ceil(q*len(boot))-1] for q in (.025,.975)],
                normal_n=ceil(((1.96+.842)*sd/.1)**2))


def comparisons(tasks):
    def total(t,a):
        return t[a]["won"] if a in ("B","C","D") else t[a]
    out={}
    for a,b in [("C","D"),("C","B"),("B","D"),("C","D_expected"),("C","R")]:
        deltas={k:(total(t,a)-total(t,b))/t["solvable"] for k,t in tasks.items()}
        out[a+"-"+b]=compare(deltas)
    x=out["C-B"]
    test=sorted(mean(d*s for d,s in zip(x["delta"].values(),signs))
                for signs in product([-1,1],repeat=len(tasks)))
    x["null"]=test
    x["p"]=sum(abs(v)>=abs(x["macro"])-1e-12 for v in test)/len(test)
    out["rates"]={den:{a:mean(total(t,a)/t[den] for t in tasks.values())
                       for a in ["B","C","D","D_expected","R"]} for den in ("n","solvable","one")}
    return out


def charge(records):
    return dict(n=len(records),steps=sum(len(r["tape"]) for r in records),
                step_us=sum(sum(r["step_us"]) for r in records),wall_us=sum(r["wall_us"] for r in records))


def budget(k):
    examples=lab.load_gz(HERE/f"examples/{k}.json.gz")
    main=lab.load_gz(HERE/f"bank/{k}.json.gz")
    labels=oracle.labels(k)
    arms=read(HERE/"arms.json")
    roles={}
    for name in ["set"+k,k+"0",k+"1"]:
        d=lab.dossier("authors" if name.startswith("set") else "pickers",name)
        calls=[v for f,v in sorted(d.items()) if f.startswith("call-")]
        roles[arms.get(name,"author")]=dict(id=name,calls=len(calls),
            seconds=calls[-1]["end"]-calls[0]["time"],
            guest_seconds=sum(c["end"]-c["time"] for c in calls),
            bytes=len(calls[-1]["work"].get("pick.py","").encode()))
    return dict(roles=roles,examples=charge(examples["cases"]+examples["adj"]),
                main=charge([r["main"] for r in main]),
                neighbors=charge([j for r in main for j in r.get("neighbors",[])]),
                reference=charge([y["reference"] for y in labels]),
                alternative=charge([b["run"] for y in labels for b in y["branches"]]),
                demo=charge([y["demo"] for y in labels if y["demo"]]),
                disagreement=[y["id"] for y in labels if y["solvable"]!=(y["reference"]["row"]["status"]=="won")],
                nodes=sum(y["visits"] for y in labels),
                queries=sum(sum(y["queries"]) for y in labels))


def compute():
    rows=list(trials())
    tasks={k:analysis([r for r in rows if r["id"][0]==k]) for k in KEYS}
    assert len(rows)==sum(t["n"] for t in tasks.values())==len({r["id"] for r in rows})
    for k,t in tasks.items():
        assert t["solvable"]>0 and t["one"]>0
        for a in "BCD":
            assert t[a]["won"]<=t[a]["hit"]<=t["one"]<=t["solvable"]<=t["n"]
    return dict(tasks=tasks,all=analysis(rows),comparisons=comparisons(tasks),
                budget={k:budget(k) for k in KEYS},rows=rows)


if __name__=="__main__":
    data=compute()
    dest=HERE/"stats.json"
    if "--write" in sys.argv:
        with dest.open("x") as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
    assert data==read(dest)
    for k,t in {**data["tasks"],"all":data["all"]}.items():
        print(k,t["n"],t["solvable"],t["one"],{a:t[a]["won"] for a in "BCD"},round(t["R"],3))
    for k in ("C-D","C-B","C-D_expected"):
        print(k,data["comparisons"][k]["macro"])
