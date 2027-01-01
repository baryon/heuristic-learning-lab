"""Create the standalone comparative player, including every blind case."""
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lock import ROOT,REPO,load,check
from evaluate import rows,cases,task
from certificate import board

TARGET = REPO/"docs/twin-halls.html"


def payload():
    summary = load(ROOT/"summary.json")
    arms = sorted(summary["assignment"],key=summary["assignment"].get)
    labels = ["base"]+[summary["selected"][a] for a in arms]
    versions = [rows("blind",v) for v in labels]
    limits = load(ROOT/"maxima.json")["blind"]
    data = []
    for i,(mode,s,c) in enumerate(cases("blind")):
        maps = board(task().make(s,mode).image())
        data.append([mode,maps,limits[i]["maximum"],
                     [[r[i]["score"],"".join(map(str,r[i]["actions"]))] for r in versions]])
    return dict(names=labels,cases=data)


def render():
    return (ROOT/"viewer.html").read_text().replace("/*DATA*/",json.dumps(payload(),separators=(",",":")))


if __name__=="__main__":
    text = render()
    if "--record" in sys.argv:
        TARGET.write_text(text)
    check(TARGET.read_text()==text,"viewer is stale")
    print("viewer OK")
