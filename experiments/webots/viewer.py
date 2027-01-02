"""Offline side-by-side timeline from the first recorded run of each route."""
import base64
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import ROOT, FRAME, load, numbers, gaps, require


def track(k):
    import cv2
    import numpy as np
    row,files = load(ROOT/"records",1,k)
    rgb = np.frombuffer(files["rgb.raw"],np.uint8).reshape(-1,120,160,3)
    points = numbers(files["trajectory.csv"])
    result = []
    for i,tick in enumerate(files["ticks.jsonl"].splitlines()):
        j,t,period,left,right,bgr = json.loads(tick)
        ok,png = cv2.imencode(".png",rgb[i,:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,5])
        require(ok and cv2.imdecode(png,cv2.IMREAD_COLOR)[:,:,::-1].tobytes()==rgb[i].tobytes(),"png")
        step,x,y,yaw,*_ = points[min(i*5+4,len(points)-1)]
        result.append([base64.b64encode(png).decode(),left,right,step/50,x,y,yaw,min(gaps(k,x,y,yaw))])
    require(len(result)==row["score"]["frames"],"missing frames")
    return result


if __name__=="__main__":
    data=[track(k) for k in ("block","double")]
    page=(ROOT/"template.html").read_text().replace("/*DATA*/",json.dumps(data,separators=(",",":")))
    p=ROOT.parents[1]/"docs/webots-z00.html"
    if "--write" in sys.argv:
        p.write_text(page)
    require(page==p.read_text(),"viewer mismatch")
    print("Verified PNG frames",*[len(d) for d in data])
