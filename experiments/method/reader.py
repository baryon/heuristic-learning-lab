"""Render first paired examples, including defeats, without resampling."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze import outcomes
from run_study import ROOT,IDS,Study,STUDIES,load,episode,require,paired


def sample(a,b):
    seen = set()
    out = []
    for name,test in [
            ("G1 新增胜局",lambda x,y:x["status"]!="won" and y["status"]=="won"),
            ("G1 退步",lambda x,y:x["status"]=="won" and y["status"]!="won"),
            ("同胜负，得分不同",lambda x,y:x["score"]!=y["score"]),
            ("同分，轨迹不同",lambda x,y:x["score"]==y["score"] and x["trace"]!=y["trace"])]:
        k = next((j for j,(x,y) in enumerate(zip(a,b,strict=True)) if j not in seen and test(x,y)
                  and (not name.startswith("同") or x["status"]==y["status"])),None)
        if k is not None:
            seen.add(k)
            out.append((name,k))
    return out or [("首局",0)]


def replay(g,version,split,row):
    s = Study(STUDIES/g)
    steps = []
    variant = "standard" if split=="test" else "stress"
    actual,_ = episode(s.judge(),s.policy(version),row["seed"],variant,steps)
    actual["mode"] = row["mode"]
    require(row==actual,"unexpected trajectory")
    return dict(score=row["score"],status=row["status"],frames=steps)


def build():
    data = load(ROOT/"summary.json")
    tasks = []
    for i in IDS:
        sides = [i+"G0",i+"G1"]
        groups = [data["studies"][g] for g in sides]
        fields = dict(info=load(ROOT/"tasks"/i/"task.json"),
                      versions=[s["selected"] for s in groups],
                      training=[s["rounds"] for s in groups])
        for split in ("test","stress"):
            summary = data[split]["tasks"][i]
            played = []
            rows = [outcomes(g,split,v) for g,v in zip(sides,fields["versions"])]
            require(paired(*rows)["gain"]==summary["pairs"]["G1-G0"]["gain"],"opening count")
            for name,k in sample(*rows):
                shows = [replay(g,v,split,r[k]) for g,v,r in zip(sides,fields["versions"],rows)]
                first = next((j for j,(a,b) in enumerate(zip(*(x["frames"] for x in shows)))
                              if a[1]!=b[1]),None)
                played.append(dict(label=name,index=k,runs=shows,first=first))
            fields[split] = dict(results=summary["outcomes"],pairs=summary["pairs"],examples=played)
        tasks.append(fields)
    payload = json.dumps(tasks,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__PAIRED__",payload)


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    path = ROOT.parents[1]/"docs"/"method.html"
    html = build()
    if args.check:
        require(path.read_text()==html,"changed page")
    else:
        path.write_text(html)
