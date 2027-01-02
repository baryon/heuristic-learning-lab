"""Illustrative pairs chosen only after locking the pilot. Draw on original RGB."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from metrics import signals, difference
from audit import evidence,read
from plot import atlas


def render(d,r):
    f=evidence(d,r)
    data=list(signals(f))
    longest=start=run=0
    for i,x in enumerate(data):
        run=run+1 if x[4] is None else 0
        if run>longest:
            start=i-run+1
            longest=run
    return dict(image=atlas(f["rgb.raw"]),rows=[[l,r,round(a,4),round(b,4)] for _,_,_,(l,r),_,(a,b) in data],
                status=r["score"]["status"],step=r["score"]["step"],longest=longest,start=start),data


def generate():
    result=read(HERE/"results.json")
    data=[]
    for k in "GV":
        d=HERE/"public"/k
        cases=result[k]["pairs"]
        ids=result[k]["summary"]["claims"][:]
        if not ids:
            complete=[int(i) for i,r in cases.items() if r["state"]=="done"]
            ids=[min(complete,key=lambda i:min(cases[str(i)][s]["post_gap_mm"] for s in "ab"))] if k=="G" else complete[:1]
        for n in ids:
            r=cases[str(n)]
            obs=[]
            entry=dict(key=k+str(n),tier=r["tier"],type="预试")
            for side in "ab":
                row=read(d/(r[side]["tag"]+".json"))
                entry[side],tape=render(d,row)
                obs.append(tape)
            entry.update(difference(*obs))
            data.append(entry)
    out=HERE.parents[1]/"docs/webots-pilot.html"
    out.write_text((HERE/"viewer.html").read_text().replace("__DATA__",json.dumps(data,separators=(",",":"))))


if __name__=="__main__":
    generate()
