"""Verify the public Z00 recordings, reconstructing the judge from straight-road geometry."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT, REV, pins, prepare, sha
from measure import ORDER, size

FRAME = 160 * 120 * 3
POSTS = {"block":[(2.4, .05)], "double":[(2.4, .05), (6.65, -.05)]}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def load(root, rep, route):
    r = json.loads((root/f"{rep}-{route}.json").read_text())
    require([rep,route,0] == [r["rep"],r["route"],r["returncode"]], "identity")
    blobs = {}
    n = 0
    for name,h in r["files"].items():
        p = root/"blobs"/(h+".gz")
        body = gzip.decompress(p.read_bytes())
        require(digest(body)==h, name)
        blobs[name] = body
        n += p.stat().st_size
    require(n==r["compressed_bytes"], "compressed bytes")
    require(r["deployed"]["worlds/road.wbt"]==pins()["sim/worlds/stock.wbt"], "world")
    require(r["deployed"]["data/hl6/driver.py"]==pins()["drivers/hl6.py"], "policy")
    return r,blobs


def numbers(raw):
    return [list(map(float,line)) for line in list(csv.reader(raw.decode().splitlines()))[1:]]


def gaps(route,x,y,yaw):
    # Signed gap between each disc and the closest point on the body.
    c,s = math.cos(yaw),math.sin(yaw)
    for px,py in POSTS[route]:
        u = c*(px-x)+s*(py-y)
        v = c*(py-y)-s*(px-x)
        yield math.hypot(u-min(.1035,max(-.1035,u)),v-min(.098,max(-.098,v)))-.072


def verdict(route,poses):
    nearest = [math.inf]*len(POSTS[route])
    for i,(step,x,y,yaw,progress,err,margin) in enumerate(poses,1):
        require(step==i and abs(progress-x)<2e-8 and abs(err-abs(y))<2e-8, "pose")
        room = .44-abs(y)-.1035*abs(math.sin(yaw))-.098*abs(math.cos(yaw))
        require(abs(room-margin)<2e-8, "road margin")
        sep = list(gaps(route,x,y,yaw))
        nearest = list(map(min,nearest,sep))
        contact = next((j for j,gap in enumerate(sep,1) if gap<=0),None)
        label = ("contact" if contact else "outside" if room<0 else "pass" if x>=8
                 else "timeout" if i==1800 else None)
        if label:
            require(i==len(poses), "trace continued after first terminal step")
            return dict(label=label,post=contact,steps=i,seconds=i*.02,x=x,min_gap_m=nearest)
    raise ValueError("no terminal event")


def check_drive(r, files):
    points = numbers(files["trajectory.csv"])
    result = verdict(r["route"],points)
    s = json.loads(files["scores.jsonl"])
    actions = numbers(files["actions.csv"])
    require(s==r["score"] and result["label"]==s["status"] and s["track"]=="Z00", "classification")
    require(s["seconds"]==result["seconds"] and round(result["x"],5)==s["progress"],"endpoint")
    require(len(actions)==s["frames"]==math.ceil(len(points)/5)<=360, "frame count")
    for i,(frame,left,right,motor,dt) in enumerate(actions):
        require(frame==i and motor==left and max(abs(left),abs(right))<=11.000001 and dt>=0, "wheels")
    if r["rep"]:
        raw = files["rgb.raw"]
        ticks = [json.loads(x) for x in files["ticks.jsonl"].splitlines()]
        require(len(raw)==len(actions)*FRAME and len(ticks)==len(actions),"RGB length")
        guard = json.loads(files["driver.log"])
        require(guard["abi"]>=3 and guard["denied"]==[13,1] and not guard["env"],"guard")
        for i,(frame,stamp,period,l,rw,bgr) in enumerate(ticks):
            require(frame==i and abs(stamp-(.4+.1*i))<1e-8 and period==100,"clock")
            require(abs(l-actions[i][1])<6e-9 and abs(rw-actions[i][2])<6e-9,"left/right")
            rgb = raw[i*FRAME:(i+1)*FRAME]
            b = bytearray(FRAME)
            for k in range(3):
                b[k::3] = rgb[2-k::3]
            require(digest(b)==bgr and (i>0 or bgr==s["first"]),"BGR vs RGB")
    return points,actions,result


def driver_check(project, files, actions):
    # No frame selection, state injection or feedback. Run the same stdin protocol.
    import cv2
    import numpy as np
    raw = files["rgb.raw"]
    png = cv2.imdecode(np.frombuffer(files["000.png"],np.uint8),cv2.IMREAD_COLOR)
    require(png.shape==(120,160,3) and png[:,:,::-1].tobytes()==raw[:FRAME], "first.png")
    tape = b"R"+b"".join(b"I"+raw[j:j+FRAME] for j in range(0,len(raw),FRAME))
    r = subprocess.run([sys.executable,"-IB","execute.py","driver.py"],input=tape,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={},cwd=project,timeout=30)
    require(r.returncode==0 and r.stdout[:1]==b"K" and len(r.stdout)==1+24*len(actions),
            "reset or driver failed "+r.stderr.decode()[:700])
    require(json.loads(r.stderr)["denied"]==[13,1],"replay confinement")
    for tick,(left,right,dt) in zip(files["ticks.jsonl"].splitlines(),struct.iter_unpack("ddd",r.stdout[1:])):
        require([left,right]==json.loads(tick)[3:5],"replayed wheel command")


def pair_stats(xs):
    return [statistics.median(xs), sorted(xs)[math.ceil(.95*len(xs))-1]]


def budget(rows):
    costs = {k:pair_stats([r[k] for r in rows])
             for k in ("wall_s","setup_s","archive_s","raw_bytes","compressed_bytes")}
    for scale in (0,600):
        factors = [scale/r["score"]["frames"] if scale else 1 for r in rows]
        costs[str(scale or "observed")] = {
            label:pair_stats([1728*v*r[k]/unit for r,v in zip(rows,factors)])
            for k,unit,label in (("wall_s",3600,"serial_hours"),("raw_bytes",1e9,"raw_GB"),("compressed_bytes",1e9,"packed_GB"))}
    return costs


def inspect(root, project=None):
    meta = json.loads((root/"environment.json").read_text())
    require(meta["upstream"]==REV and "R2027a" in meta["webots"], "revision")
    for k,v in meta["scripts"].items():
        require(sha(ROOT/k)==v,k)
    all_rows = []
    seen = set()
    refs,groups = {},{}
    for rep,route in ORDER:
        r,files = load(root,rep,route)
        poses,actions,event = check_drive(r,files)
        new = set(r["files"].values())-seen
        require(r["added_bytes"]==sum((root/"blobs"/(h+".gz")).stat().st_size for h in new),"sharing")
        seen.update(new)
        if rep==0:
            refs[route] = (poses,actions)
            groups[route] = []
            continue
        if project:
            require(sha(project/"sim/execute.py")==r["deployed"]["execute.py"] and
                    sha(project/"sim/bench.py")==r["deployed"]["controllers/bench/bench.py"],"instrumentation")
            driver_check(project,files,actions)
        ref,act = refs[route]
        exact = poses==ref and [a[:4] for a in actions]==[a[:4] for a in act]
        pos = max(math.hypot(x[1]-y[1],x[2]-y[2]) for x,y in zip(poses,ref))
        groups[route].append(dict(**event, identical_reference=exact,offset_m=pos))
        all_rows.append(r)
    require(len(seen)==len(list((root/"blobs").iterdir())), "unreferenced blobs")
    require([r["utc"] for r in all_rows]==sorted({r["utc"] for r in all_rows}),"order")
    details = {}
    for route,ev in groups.items():
        rows = [r for r in all_rows if r["route"]==route]
        span = max(x["steps"] for x in ev)-min(x["steps"] for x in ev)
        counts = {k:len({v["files"][k] for v in rows}) for k in ("000.png","trajectory.csv","rgb.raw","ticks.jsonl")}
        same = len({(v["label"],v["post"]) for v in ev})==1 and ev[0]["label"] in ("pass","contact")
        details[route] = dict(events=ev, span_ms=20*span, unique=counts, budget=budget(rows),
            first_rgb=digest(gzip.decompress((root/"blobs"/(rows[0]["files"]["rgb.raw"]+".gz")).read_bytes())[:FRAME]),
            consistent=same and span<=5 and all(e["identical_reference"] for e in ev))
    return dict(routes=details,budget=budget(all_rows),frames=sum(x["score"]["frames"] for x in all_rows),
                physical_steps=sum(e["steps"] for g in groups.values() for e in g),
                total_bytes=size(root),blob_bytes=size(root/"blobs"),
                unique_blobs=len(seen),observed_gates=all(d["consistent"] for d in details.values()))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--checkout",type=Path)
    p.add_argument("--records",type=Path,default=ROOT/"records")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as work:
        project = None
        if args.checkout:
            project=Path(work)/"project"
            prepare(args.checkout,project)
            shutil.copyfile(project/"drivers/hl6.py",project/"driver.py")
            shutil.copyfile(project/"sim/execute.py",project/"execute.py")
        result=inspect(args.records,project)
    if args.save:
        args.save.open("x").write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    elif args.records==ROOT/"records":
        require(result==json.loads((ROOT/"summary.json").read_text()),"summary")
    else:
        print(json.dumps(result))
    for k,v in result["routes"].items():
        print(k,v["events"][0],v["unique"],v["span_ms"],"ms")
    print(result["frames"],"frames",result["physical_steps"],"physics steps; RGB replay",bool(args.checkout))
    require(result["observed_gates"],"see dispersion and original traces")


if __name__=="__main__":
    main()
