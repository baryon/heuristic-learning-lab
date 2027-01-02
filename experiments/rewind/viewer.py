"""Generate an offline map of ALL failed-side single-action replacements."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import dossier,actions,read,runtime,task
from confirm import unpack


def view_state(k,g):
    if k=="A":
        return f"铆头 {g.head} · 耗能 {g.energy}/32 · 装好 {g.count} 件"
    if k=="K":
        return f"左右架 {g.stands[0]}、{g.stands[1]} · 支出 {g.cost}/9 · 节约 {g.score}"
    return f"栏底 {g.bottom[0]}、{g.bottom[1]} 行 · 已排入 {g.score} 篇"


def scene(k,p,seq,expected):
    g=runtime.load_task(task(k)).Game(p.copy())
    tape=[view_state(k,g)]
    for a in seq:
        g.step(a)
        tape.append(view_state(k,g))
    assert g.status==expected
    return dict(actions=seq,states=tape,won=g.status=="won")


def data():
    items=[]
    for row in read(HERE/"probe.json")["rows"]:
        n,i=row["name"],row["id"]
        k=n[0]
        d=dossier(n)
        case=d["ledger.json"][str(i)]
        a,b=case["body"]["a"],case["body"]["b"]
        entry=dict(name=n,id=i,loss=row["loss"],first=row["first"],solvable=row["solvable"],
                   submitted=row.get("submitted"),a=a,b=b,
                   control=scene(k,a,actions(case["a"]),"won"),base=scene(k,b,actions(case["b"]),"lost"),
                   reasons=[v[2] for v in case["b"]["tape"]],branches=[])
        if "path" in row:
            entry["plan"]=scene(k,b,row["path"],"won")
        for r in unpack(HERE/f"branches/{n}-{i}.json.gz"):
            t,u=r["t"],r["u"]
            if "error" in r:
                entry["branches"].append(dict(t=t,u=u,error=r["error"]))
                continue
            run=r["run"]
            result=scene(k,b,run["actual"],run["row"]["status"])
            tried=any(s["state"]=="done" and s["charge"]==1 and
                (s["body"]["source"],s["body"]["t"],s["body"]["u"])==(i,t,u)
                for s in d["ledger.json"].values())
            entry["branches"].append(dict(t=t,u=u,used=tried,**result))
        items.append(entry)
    return items


def render():
    raw=json.dumps(data(),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("/*DATA*/",raw)


if __name__=="__main__":
    dest=HERE.parents[1]/"docs/rewind.html"
    if "--write" in sys.argv:
        dest.write_text(render())
    assert dest.read_text()==render()
    print(len(data()),"paired failures, all displayed trajectories verified")
