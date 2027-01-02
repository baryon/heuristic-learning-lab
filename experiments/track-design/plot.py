"""Build a self-contained viewer from repeat 1. No inference on future trials."""
import base64
import json
from pathlib import Path
import sys

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import read, evidence
from road import Judge, station, samples, local

OUT=HERE.parents[1]/"docs/webots-tracks.html"


def atlas(raw):
    frames=np.frombuffer(raw,np.uint8).reshape(-1,120,160,3)
    padded=np.pad(frames,((0,-len(frames)%10),(0,0),(0,0),(0,0)))
    sheet=padded.reshape(-1,10,120,160,3).transpose(0,2,1,3,4).reshape(-1,1600,3)
    ok,b=cv2.imencode(".png",sheet[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,6])
    assert ok and np.array_equal(sheet,cv2.imdecode(b,cv2.IMREAD_COLOR)[:,:,::-1])
    return "data:image/png;base64,"+base64.b64encode(b).decode("ascii")


def record(key,s,j,driver):
    d=HERE/"public"
    row=read(d/f"{key}-{driver}-1.json")
    raw=evidence(d,row)
    ticks=np.array([json.loads(line)[2:5] for line in raw["ticks.jsonl"].splitlines()])
    actions=[json.loads(line)[2:4] for line in raw["actions.jsonl"].splitlines()]
    # Signed distance from axle to the nearest centerline chord.
    line=np.mean(np.asarray([side for _,side in j.sides]),axis=0)
    edge=np.diff(line,axis=0)
    diff=ticks[:,None,:2]-line[:-1]
    t=np.clip((diff*edge).sum(axis=2)/(edge*edge).sum(axis=1),0,1)
    vector=diff-t[:,:,None]*edge
    dist=np.linalg.norm(vector,axis=2)
    i=np.arange(len(ticks))
    n=dist.argmin(axis=1)
    sign=np.sign(edge[n,0]*vector[i,n,1]-edge[n,1]*vector[i,n,0])
    err=dist[i,n]*sign*1000
    peak=int(abs(err).argmax())
    closest=None
    if j.posts:
        gaps=[]
        for pose in ticks:
            points=[(*local((x,y),pose),r) for x,y,r in j.posts]
            gaps.append(min(np.hypot(max(abs(x)-.1035,0),max(abs(y)-.098,0))-r for x,y,r in points))
        closest=int(np.argmin(gaps))
    frames=[]
    for k,(left,right) in enumerate(actions):
        frames.append([*ticks[k*5].round(5),round(left,3),round(right,3),round(err[k*5],2)])
    return dict(uri=atlas(raw["rgb.raw"]),frames=frames,
                result=row["score"]["status"],steps=row["score"]["step"],
                peak=peak,error=round(err[peak],2),
                closest=closest,gap=round(gaps[closest]*1000,2) if j.posts else None)


def main():
    scenes={}
    metrics={}
    for key,table in read(HERE/"results.json")["public"].items():
        s=read(HERE/f"scenes/{key}.json")
        j=Judge(s)
        seg=s["segments"]
        def curve(a,b,d):
            return [[round(x,4),round(y,4)] for x,y,_ in
                    (station(seg,u,d) for u in samples(seg,a,b))]
        r=dict(scope=table["scope"],sides=[np.asarray(v).round(4).tolist() for _,v in j.sides],
               posts=j.posts,paint=[[curve(a,b,d),w] for a,b,d,w in s["paint"]],
               gates=[[*g,j.h] for g in j.gates],runs=[])
        metrics[key]={}
        for driver in ("candidate","witness"):
            run=record(key,s,j,driver)
            metrics[key][driver]={k:v for k,v in run.items() if k not in ("uri","frames")}
            r["runs"].append(run)
        scenes[key]=r
    text=(HERE/"viewer.html").read_text().replace("__DATA__",json.dumps(scenes,separators=(",",":")))
    OUT.write_text(text)
    (HERE/"tracking.json").write_text(json.dumps(metrics,indent=2)+"\n")


if __name__=="__main__":
    main()
