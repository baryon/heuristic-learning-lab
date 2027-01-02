"""Cold-start evidence, including rejected calibrations. No simulator on replay."""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
from math import ceil, hypot, isfinite, cos, sin
import argparse
import gzip
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import check, compile_world, prepare, sha, SEEDS, CONTROLS
from check import FAMILY
from road import Judge, A, B, local

FRAME=160*120*3


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text())


def evidence(d,r):
    res={}
    for name,h in r["files"].items():
        raw=gzip.decompress((d/"blobs"/(h+".gz")).read_bytes())
        assert digest(raw)==h
        res[name]=raw
    return res


def replay(project,r,f,actions):
    shutil.copyfile(HERE/"drivers"/(r["driver"]+".py"),project/"driver.py")
    assert sha(project/"execute.py")==r["inputs"]["private/execute.py"]
    rgb=f["rgb.raw"]
    data=b"R"+b"".join(b"I"+rgb[i:i+FRAME] for i in range(0,len(rgb),FRAME))
    result=subprocess.run([sys.executable,"-IB","execute.py","driver.py"],cwd=project,env={},
                          input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    assert result.returncode==0 and json.loads(result.stderr)["denied"]==[13,1]
    assert result.stdout[:1]==b"K" and len(result.stdout)==1+24*len(actions)
    for row,out in zip(actions,struct.iter_unpack("ddd",result.stdout[1:])):
        assert row[2:4]==list(out[:2])


def inspect(d,r,s,template,project,original=False,control=False):
    assert r["code"]==0
    f=evidence(d,r)
    assert sum(map(len,f.values()))==r["raw"]
    assert sum((d/"blobs"/(h+".gz")).stat().st_size for h in r["files"].values())==r["compressed"]
    assert r["inputs"]["private/driver.py"]==sha(HERE/"drivers"/(r["driver"]+".py"))
    assert r["inputs"]["road.py"]==sha(HERE/"road.py")
    assert r["inputs"]["bench.py"]==sha(HERE/("legacy/bench-v0.py" if original else "bench.py"))
    assert json.loads(f["scene.json"])==s and r["inputs"]["scene.json"]==digest(f["scene.json"])
    if template:
        assert digest(compile_world(template,s,control).encode())==r["world"]
    guard=json.loads(f["driver.log"])
    assert guard["denied"]==[13,1] and guard["env"]==0 and guard["abi"]>=3
    score=r["score"]
    assert json.loads(f["score.json"])==score
    actions=list(map(json.loads,f["actions.jsonl"].splitlines()))
    assert len(f["rgb.raw"])==len(actions)*FRAME==score["frames"]*FRAME
    if project:
        replay(project,r,f,actions)
    for n,row in enumerate(actions):
        i,t,l,right,l1,r1,h,dt=row
        assert i==n and abs(t-.4-n*.1)<1e-7 and [l,right]==[l1,r1]
        assert max(abs(l),abs(right))<=11 and dt>=0
        raw=f["rgb.raw"][n*FRAME:(n+1)*FRAME]
        reverse=bytearray(len(raw))
        for j in range(3):
            reverse[j::3]=raw[2-j::3]
        assert digest(reverse)==h
    j=Judge(s)
    ticks=f["ticks.jsonl"].splitlines()
    assert score["step"]==len(ticks)-1 and ceil(score["step"]/5)==len(actions)<=600
    nearest=float("inf")
    for idx,line in enumerate(ticks):
        n,t,x,y,a,z,parts,native,geom,count,status,*extra=json.loads(line)
        assert idx==n and abs(t-.4-n*.02)<1e-7 and all(map(isfinite,[x,y,a,z]))
        pose=x,y,a
        if idx:
            assert hypot(x-prev[0],y-prev[1])<.012
        else:
            assert abs(x)+abs(y-s["offset"])+abs(a-s["yaw"])<.001
        prev=pose
        if not original:
            hits,above=extra
            assert native==sorted({row[0] for row in hits})
            assert all(score["post"][str(row[1])]==row[0] for row in hits)
            assert bool(above)==bool(native)
            assert all(any(max(abs(x-y) for x,y in zip(p[1:],q[2:]))<1e-6 for q in hits) for p in above)
        assert (status,geom)==j.tick(pose,native,n) and count==j.count
        assert status==(score["status"] if idx==len(ticks)-1 else "")
        for px,py,radius in j.posts:
            u,v=local((px,py),pose)
            nearest=min(nearest,hypot(max(abs(u)-A,0),max(abs(v)-B,0))-radius)
        if status=="pass":
            assert count==3
            end=j.gates[-1]
            corners=[(x+i*cos(a)-k*sin(a),y+i*sin(a)+k*cos(a)) for i in (-A,A) for k in (-B,B)]
            assert min(local(p,end)[0] for p in corners)>=-1e-8
    assert count==score["gates"]
    if r["tag"]=="barrier":
        assert geom==[0] and native==([] if original else [0])
    return round(nearest*1000,4) if isfinite(nearest) else None


def stats(xs):
    return [round(median(xs),6),round(sorted(xs)[ceil(.95*len(xs))-1],6)]


def batch(project,template,public):
    sets={}
    for name in ("controls-v0","controls"):
        d=HERE/name
        original=name.endswith("v0")
        sets[name]={}
        for tag,driver,s,status in CONTROLS:
            r=read(d/(tag+".json"))
            sc=r["score"]
            assert r["driver"]==driver and sc["status"]==status
            inspect(d,r,s,template,project,original,True)
            sets[name][tag]=[status,sc["step"]]
    rows=[]
    table={}
    d=public
    for name,path in [("controls-v0",HERE/"controls-v0"),("controls",HERE/"controls"),("public",d)]:
        for file,h in read(path/"source.json").items():
            if file=="bench.py" and name=="controls-v0":
                file="legacy/bench-v0.py"
            assert sha(HERE/file)==h,file
    for k,family in FAMILY.items():
        for i,e in SEEDS:
            key=f"{k}{i}"
            s=read(HERE/"scenes"/(key+".json"))
            assert s==family.sample(i,e)
            row=dict(scope=check(k,s))
            table[key]=row
            for driver in ("candidate","witness"):
                group=[]
                for rep in range(1,4):
                    tag=f"{key}-{driver}-{rep}"
                    r=read(d/(tag+".json"))
                    assert r["tag"]==tag and r["driver"]==driver
                    r["gap"]=inspect(d,r,s,template,project)
                    rows.append(r)
                    group.append(r)
                outcomes=[g["score"]["status"] for g in group]
                steps=[g["score"]["step"] for g in group]
                tapes=[evidence(d,r) for r in group]
                logs=[list(map(json.loads,t["ticks.jsonl"].splitlines())) for t in tapes]
                drift=max(hypot(p[2]-q[2],p[3]-q[3]) for triple in zip(*logs)
                          for p in triple for q in triple)
                commands={tuple(tuple(json.loads(line)[2:4]) for line in t["actions.jsonl"].splitlines())
                          for t in tapes}
                gap=group[0]["gap"]
                row[driver]=dict(outcomes=outcomes,steps=steps,distinct_commands=len(commands),max_xy_m=float(format(drift,".12g")),
                    delta_ms=20*(max(steps)-min(steps)),stable=len(set(outcomes))==1 and max(steps)-min(steps)<=5,
                    distinct_rgb=len({g["files"]["rgb.raw"] for g in group}),
                    distinct_poses=len({g["files"]["ticks.jsonl"] for g in group}),
                    nearest_mm=min(g["gap"] for g in group) if gap is not None else None)
    return dict(controls=sets,public=table,summary=dict(
        records=len(rows),outcomes=Counter(r["score"]["status"] for r in rows),
        frames=sum(r["score"]["frames"] for r in rows),
        steps=sum(r["score"]["step"] for r in rows),
        bytes=sum(p.stat().st_size for p in d.rglob("*") if p.is_file()),
        seconds=sum(r["wall_s"] for r in rows),
        stats={col:stats([r[col] for r in rows]) for col in ("wall_s","raw","compressed","setup_s","archive_s")},
        frame_stats=stats([r["score"]["frames"] for r in rows])))


def authors():
    manifest=read(HERE/"authors/manifest.json")
    for k in FAMILY:
        d=HERE/"families"/k
        path=HERE/"authors"/(k+".json.gz")
        assert sha(path)==manifest[k]["raw"]
        raw=json.loads(gzip.decompress(path.read_bytes()))
        for i in range(manifest[k]["calls"]):
            c=json.loads(raw[f"call-{i:02d}.json"])
            w=c["witness"]
            assert w["uid"]==1000 and w["env"]==0 and w["net"]==["lo"]
            assert all(x.startswith("loop") for x in w["block"])
            assert c["files"]["brief"]==raw["brief"]
        assert c["log"].strip()=="SEAL"
        for name,h in manifest[k]["files"].items():
            assert sha(d/name)==h
            assert (d/name).read_text().split()==c["files"][name].split()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--src",type=Path)
    parser.add_argument("--public",type=Path,default=HERE/"public")
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("assertions required")
    authors()
    with tempfile.TemporaryDirectory() as tmp:
        project=template=None
        if args.src:
            pin=Path(tmp)/"pin"
            prepare(args.src,pin)
            template=(args.src/"sim/worlds/stock.wbt").read_text()
            project=Path(tmp)/"private"
            project.mkdir()
            shutil.copyfile(pin/"sim/execute.py",project/"execute.py")
        results=batch(project,template,args.public)
        print(json.dumps(results,indent=2))
