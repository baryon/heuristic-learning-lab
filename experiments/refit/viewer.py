"""Offline comparison of the six actual test trajectories per scene."""
import base64
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab49 as lab


def frame(k,rgb):
    if k=="F":
        return f"相位 {rgb[1]}　上一动作 {rgb[2]}　得分 {rgb[11]}"
    if k=="G":
        return f"积尘 {rgb[0]} / {rgb[1]} / {rgb[2]}　接头 {'空甲乙丙'[rgb[9]]}　得分 {rgb[11]}"
    return f"位置 {rgb[25]-128}　速度 {rgb[26]-128}　脉冲 {rgb[27]-128}　得分 {rgb[28]}"


def scene(m,k,r,n):
    run=r["runs"][n]
    g=lab.game(m,r["p"],r["changed"])
    states=[]
    actions=[]
    reasons=[]
    for enc,u,why in run["tape"]:
        if enc is None or type(u) is not int or u not in range(m.ACTIONS):
            break
        assert g.image()==base64.b64decode(enc)
        states.append(frame(k,g.image()))
        actions.append(u)
        reasons.append(why)
        g.step(u)
    states.append(frame(k,g.image()))
    outcome=run["row"]["status"]
    if outcome in ("won","lost"):
        assert g.status==outcome and g.score==run["row"]["score"]
    return dict(states=states,actions=actions,reasons=reasons,status=outcome,score=run["row"]["score"])


def items():
    stats=lab.read(HERE/"stats.json")["tasks"]
    for k in lab.KEYS:
        m=lab.module(k)
        rows=lab.load(HERE/f"test/{k}.json.gz")
        joint=lab.load(HERE/f"joint/{k}.json.gz")["rows"]
        for i,d in enumerate(joint):
            a,b=rows[2*i:2*i+2]
            assert d["p"]==a["p"]==b["p"]
            units={}
            for arm in ["V0","B","C"]:
                n=stats[k][arm]["id"]
                units[arm]=dict(id=n,selected=stats[k][arm]["selected"],
                                pair=[scene(m,k,r,n) for r in (a,b)])
            yield dict(task=k,title=m.info["title"],index=i,limit=m.info["limit"],rules=m.info["rules"],
                       p=a["p"],joint=d["joint"],both=d["both"],witness=d["proof"].get("paths"),
                       feasible=[r["truth"]["actions"] is not None for r in (a,b)],units=units)


def render(data):
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (HERE/"viewer.html").read_text().replace("/*DATA*/",raw)


if __name__=="__main__":
    data=list(items())
    dest=lab.ROOT/"docs/refit.html"
    page=render(data)
    if "--write" in sys.argv:
        dest.write_text(page)
    assert dest.read_text()==page
    print(len(data),"paired scenes and",len(data)*6,"program trajectories checked")
