"""Seal a local copy of the upstream inputs. Publish digests, not the upstream sources."""
from pathlib import Path
import argparse
import csv
import io
import json
import math
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import digest,load,numbers,require,FRAME
from build import ROOT, REV, pins, verify

HISTORY = "data/05-06/rows.csv"


def snapshot(src):
    verify(src)
    buf = io.BytesIO()
    index = {}
    with zipfile.ZipFile(buf, "w") as z:
        for key in sorted([*pins(),HISTORY]):
            body = subprocess.check_output(["git","-C",src,"show",REV+":"+key])
            require(body==(src/key).read_bytes(),key)
            index[key]=dict(sha256=digest(body),blob=subprocess.check_output(
                ["git","-C",src,"rev-parse",REV+":"+key],text=True).strip())
            z.writestr(zipfile.ZipInfo(key),body)
    return buf.getvalue(),index


def compare(src,archive,index):
    cross = {}
    raw,orders = [],[]
    tracks = []
    with (src/HISTORY).open() as f:
        old = {r["engine"]:r for r in csv.DictReader(f) if r["track"]=="Z00" and r["model"]=="hl6"}
    for k in ("block","double"):
        s,files=load(ROOT/"records",1,k)
        current = numbers(files["trajectory.csv"])
        hist = numbers((src/"data/Z00"/(k+".csv")).read_bytes())
        require(len(hist)==len(current),"history length")
        cross[k]=dict(old_bgr=old[k]["first"],new_bgr=s["score"]["first"],
                      old_result=old[k]["status"],new_result=s["score"]["status"],
                      max_xy_m=max(math.dist(a[1:3],b[1:3]) for a,b in zip(hist,current)),
                      max_angle_rad=max(abs(a[3]-b[3]) for a,b in zip(hist,current)))
        raw.append(files["rgb.raw"])
        orders.append([json.loads(t)[3:5] for t in files["ticks.jsonl"].splitlines()])
        tracks.append(current)
    different = [i for i in range(len(orders[1])) if
                 raw[0][i*FRAME:(i+1)*FRAME]!=raw[1][i*FRAME:(i+1)*FRAME]]
    commands = [i for i,(a,b) in enumerate(zip(*orders)) if a!=b]
    return dict(commit=REV,zip_sha256=digest(archive),inputs=index,history=cross,
                pair=dict(first_different_rgb=min(different),different_frames=len(different),
                          different_commands=commands,frames_compared=len(orders[1]),
                          max_xy_m=max(math.dist(a[1:3],b[1:3]) for a,b in zip(*tracks))))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--save",action="store_true")
    p.add_argument("--archive",type=Path)
    args = p.parse_args()
    payload,index = snapshot(args.source)
    info = compare(args.source,payload,index)
    if args.archive:
        args.archive.open("xb").write(payload)
    if args.save:
        (ROOT/"source.json").open("x").write(json.dumps(info,indent=2,sort_keys=True)+"\n")
    require(info==json.loads((ROOT/"source.json").read_text()),"source")
    print(info["pair"])
