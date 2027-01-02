"""Validate a separately regenerated batch against the published reference."""
import sys
import json
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import ROOT, ORDER, require, load, numbers

if __name__=="__main__":
    newer=Path(sys.argv[1])
    for rep,route in ORDER:
        a,af=load(ROOT/"records",rep,route)
        b,bf=load(newer,rep,route)
        observations=["trajectory.csv","000.png"]
        if rep:
            observations+=["ticks.jsonl","rgb.raw"]
        errors=[name for name in observations if af[name]!=bf[name]]
        if [v[:4] for v in numbers(af["actions.csv"])]!=[v[:4] for v in numbers(bf["actions.csv"])]:
            errors.append("actions")
        require(not errors,(rep,route,errors))
        require(a["deployed"]==b["deployed"],"inputs")
        print(rep,route,b["score"]["frames"],b["score"]["status"],"OK")
