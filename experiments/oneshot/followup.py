"""Post-result diagnostics only. Never call a selector, sample a scene or amend a score."""
from copy import deepcopy
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab


def explain_water(i):
    truth=lab.load_gz(HERE/f"truth/{i}.json.gz")
    assert i.startswith("W") and not truth["solvable"]
    states=[(lab.module("W").Game(truth["params"].copy()),"")]
    nodes=1
    days=[]
    for day in range(7):
        if not states:
            break
        record=dict(day=day+1,flow=states[0][0].flow[day],demand=list(states[0][0]._demand()),attempts=[])
        live=[]
        for g,prefix in states:
            for u in range(3):
                h=deepcopy(g)
                h.step(u)
                nodes+=1
                record["attempts"].append(dict(prefix=prefix,water=g.water,choice=u,after=h.water,status=h.status))
                if h.status!="lost":
                    live.append((h,prefix+str(u)))
        states=live
        record["remaining"]=len(live)
        days.append(record)
    assert not states and nodes==truth["visits"]
    return dict(nodes=nodes,days=days)


def details():
    rows=lab.read(HERE/"stats.json")["rows"]
    groups={}
    for k in (*lab.KEYS,"all"):
        part=[v for v in rows if k=="all" or v["id"].startswith(k)]
        one=[r for r in part if r["minimum"]==1]
        def ids(entries):
            return [v["id"] for v in entries]
        groups[k]=dict(different=ids(v for v in part if v["B"]["pair"]!=v["C"]["pair"]),
            different_one=ids(v for v in one if v["B"]["pair"]!=v["C"]["pair"]),
            below_half_wins={a:ids(v for v in one if v[a]["won"] and v[a]["prob"]<.5) for a in "BC"},
            only_one_winning_option=ids(v for v in one if v["possible"]==1),
            D_time_right_action_wrong=ids(v for v in one if v["D"]["hit"] and not v["D"]["won"]),
            misses=ids(v for v in part if not v["solvable"] and v["B"]["forecast"] and v["C"]["forecast"]))
    logs={}
    for n in lab.read(HERE/"arms.json"):
        d=lab.dossier("pickers",n)
        calls={f:r for f,r in d.items() if f.startswith("call-")}
        versions={}
        for f,rec in sorted(calls.items()):
            if "pick.py" in rec["work"]:
                versions.setdefault(lab.digest(rec["work"]["pick.py"]),f)
        logs[n]=dict(versions=versions,exceptions=[f for f,r in calls.items()
                                      if r.get("error") or "Traceback" in r.get("log","")])
    return dict(groups=groups,development=logs,water={i:explain_water(i) for i in groups["all"]["misses"]})


if __name__=="__main__":
    data=details()
    dest=HERE/"followup.json"
    if "--write" in sys.argv:
        with dest.open("x") as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write("\n")
    assert lab.read(dest)==data
    print(data["groups"]["all"])
    print({n:(len(r["versions"]),r["exceptions"]) for n,r in data["development"].items()})
    print({i:[d["remaining"] for d in r["days"]] for i,r in data["water"].items()})
