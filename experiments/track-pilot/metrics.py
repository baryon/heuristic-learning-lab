"""Read-only post hoc diagnostics. They never reach the trial desk."""
from pathlib import Path
from math import hypot
from bisect import bisect_left
import sys
import json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pairs import digest
from road import station, samples
from audit import FRAME, evidence


def layout(scene):
    # Collapse equivalent segmentation. Compare the actual metric centerline,
    # disks and paint, independent of JSON ordering. Also test full RGB separately.
    seg=scene["segments"]
    length=sum(v for v,_ in seg)
    points=[station(seg,length*i/1000) for i in range(1001)]
    disks=sorted((*station(seg,u,d)[:2],r) for u,d,r in scene["posts"])
    def numbers(values):
        return [round(float(x),6)+0. for x in values]
    base=dict(length=round(float(length),6),points=list(map(numbers,points)),
              disks=list(map(numbers,disks)),pose=numbers([scene[k] for k in ("width","offset","yaw")]))
    painted=dict(base,paint=sorted(map(numbers,scene["paint"])),
                 color=numbers(scene["road"]+scene["edge"]+scene["verge"]+[scene["sun"]]))
    return digest(base),digest(painted)


def peak(scene,tape):
    total=sum(a for a,_ in scene["segments"])
    seg=scene["segments"]
    path=[station(seg,u)[:2] for u in samples(seg,-1,total+1)]
    xs=[p[0] for p in path]
    segments=[(x,y,u-x,v-y,(u-x)**2+(v-y)**2)
              for (x,y),(u,v) in zip(path,path[1:])]
    maximum=-1
    for line in tape.splitlines():
        step,_,x,y=json.loads(line)[:4]
        i=bisect_left(xs,x)
        best=min((x-a)**2+(y-b)**2 for a,b in path[max(0,i-1):i+1])
        d=best**.5+1e-9
        for ax,ay,u,v,q in segments[max(bisect_left(xs,x-d)-1,0):bisect_left(xs,x+d)]:
            t=min(1,max(0,((x-ax)*u+(y-ay)*v)/q))
            best=min(best,(x-ax-t*u)**2+(y-ay-t*v)**2)
        if best>maximum:
            maximum=best
            event=step
    return [round(maximum**.5*1000,3),event]


def signals(blob):
    raw=blob["rgb.raw"]
    for i,line in enumerate(blob["actions.jsonl"].splitlines()):
        row=json.loads(line)
        start=i*FRAME+55*480
        strip=raw[start:start+480]
        cells=[k for k in range(160) if min(strip[3*k:3*k+3])>133]
        left=max((k for k in cells if k<80),default=None)
        right=min((k for k in cells if k>=80),default=None)
        target=None if left is None or right is None else left+right
        yield (row[6],strip,cells,(left,right),target,row[2:4])


def difference(a,b):
    names=("image","row55","mask","edges","sum","wheels")
    first={k:None for k in names}
    counts={k:0 for k in names}
    for i,(x,y) in enumerate(zip(a,b)):
        for key,u,v in zip(names,x,y):
            if u!=v:
                if first[key] is None:
                    first[key]=i
                counts[key]+=1
    return dict(common=min(len(a),len(b)),first=first,counts=counts)


def side(d,r,s,gap):
    f=evidence(d,r)
    path,scene=layout(s)
    data=list(signals(f))
    longest=run=0
    for item in data:
        run=run+1 if item[4] is None else 0
        longest=max(longest,run)
    return dict(result=r["score"]["status"],frames=len(data),step=r["score"]["step"],
                missing=sum(item[4] is None for item in data),longest=longest,
                peak_mm_step=peak(s,f["ticks.jsonl"]),post_gap_mm=gap,
                geometry=path,scene=scene,rgb=r["files"]["rgb.raw"],
                wheels=digest([item[5] for item in data]),tag=r["tag"]),data
