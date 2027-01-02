"""Reconstruct every selectable path from the task judge before exporting."""
from pathlib import Path
import base64
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab
import oracle
from stats import divergence


def state(k,g):
    if k=="P":
        return f"交付 {g.score}/10　待续 {g.progress.count(1)}　剩 {g.remaining} 拍"
    if k=="Q":
        need=(4*sum(g.sizes)+4)//5
        line="、".join(str(n) for n,s in zip(g.sizes,g.state) if s==100)
        lift=("在站" if g.ready else "返程") if g.status=="playing" else "收班"
        return f"已送 {g.score} 人　目标 {need}　{lift}　排队 {line or '空'}"
    flow=f"　来水 {g.flow[g.day]}" if g.status=="playing" else ""
    return "存水 "+" / ".join(map(str,g.water))+flow+f"　完成 {g.score} 天"


def scene(mod,k,p,row):
    g=mod.Game(p.copy())
    frames=[state(k,g)]
    proposed=[v[1] for v in row["tape"]]
    actions=row.get("actual",proposed)
    for u,(enc,a,why) in zip(actions,row["tape"],strict=True):
        assert g.image()==base64.b64decode(enc)
        g.step(u)
        frames.append(state(k,g))
    assert g.status==row.get("row",row)["status"] and g.score==row.get("row",row)["score"]
    return dict(actions=actions,proposed=proposed,why=[v[2] for v in row["tape"]],
                frames=frames,won=g.status=="won")


def data():
    pred=lab.read(HERE/"predictions.json")
    for k in lab.KEYS:
        mod=lab.module(k)
        for r,y in zip(lab.failures(k),oracle.labels(k),strict=True):
            i=r["id"]
            p=r["main"]["p"]
            base=scene(mod,k,p,r["main"])
            group,_=divergence(r)
            c=next((s for s in r["neighbors"] if s["row"]["status"]=="won"),None)
            branches=[dict(t=b["t"],u=b["u"],**scene(mod,k,p,b["run"])) for b in y["branches"]]
            picks={}
            for arm,v in pred[i].items():
                if "error" in v:
                    picks[arm]=dict(error=v["error"])
                    continue
                pick=v["choice"]
                b,=[b for b in branches if b["t"]==pick["t"] and b["u"]==pick["u"]]
                out=lab.read(HERE/f"results/{i}-{arm}.json")
                if "run" in out:
                    assert dict(t=b["t"],u=b["u"],**scene(mod,k,p,out["run"]))==b
                picks[arm]=dict(**pick,won=b["won"] and "run" in out,error=out.get("error"))
            plan=scene(mod,k,p,y["demo"]) if y["demo"] else None
            yield dict(id=i,k=k,title=mod.info["title"],p=p,minimum=y["minimum"],base=base,group=group,
                       n=mod.ACTIONS,branches=branches,picks=picks,plan=plan,edits=y["edits"],
                       neighbor=dict(p=c["p"],**scene(mod,k,c["p"],c)) if c else None)


def render(items):
    payload=json.dumps(items,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("/*DATA*/",payload)


if __name__=="__main__":
    items=list(data())
    dest=HERE.parents[1]/"docs/oneshot.html"
    html=render(items)
    if "--write" in sys.argv:
        dest.write_text(html)
    assert dest.read_text()==html
    print(len(items),"cases",sum(len(d["branches"]) for d in items),"branches verified")
