"""Secondary diagnostic only. Original eligibility rules remain unchanged."""
from pathlib import Path
from collections import defaultdict
import json
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from metrics import signals
from audit import read, evidence
from pairs import digest


def groups(rows):
    result={}
    for k in rows[0]:
        q=defaultdict(list)
        for j,row in enumerate(rows):
            q[row[k]].append(j+1)
        result[k]=list(q.values())
    return result


def summarize():
    answer={}
    for label,claim in read(ROOT/"repeats.json")["claims"].items():
        rows=[]
        folder=ROOT/"confirm/runs"
        for i in ("1","2","3"):
            report=claim["pairs"][i]
            s=report["inputs"]["b"]
            r=read(folder/(report["first_run"]["bc"]["tag"]+".json"))
            data=evidence(folder,r)
            tape=list(signals(data))
            rows.append(dict(scene=report["first_run"]["bc"]["scene"],
                        geometry=report["first_run"]["bc"]["geometry"],
                        without_final_straight_or_color=digest([s["segments"][:-1],s["width"],
                            s["offset"],s["yaw"],s["paint"],s["posts"]]),
                        rgb=r["files"]["rgb.raw"],row55=digest([t[1].hex() for t in tape]),
                        mask=digest([t[2] for t in tape]),selection=digest([t[3] for t in tape]),
                        commands=digest([t[5] for t in tape])))
        answer[label]=groups(rows)
    return answer


if __name__=="__main__":
    print(json.dumps(summarize(),sort_keys=True,indent=2))
