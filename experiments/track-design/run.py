"""Launch a new private Webots project and persist all cold-start evidence."""
from pathlib import Path
import argparse
import datetime
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"webots")]
from measure import write, environment, describe, XVFB, prepare, sha
from check import BASE, SEEDS, check
from compiler import compile_world

CONTROLS=[
    ("clear","ahead",BASE,"pass"),
    ("barrier","ahead",dict(BASE,posts=[[1.2,0,.08]]),"contact"),
    ("veer","arc",BASE,"outside"),
    ("wait","stopped",BASE,"timeout"),
]


def archive(out,raw):
    h=hashlib.sha256(raw).hexdigest()
    file=out/"blobs"/(h+".gz")
    if not file.exists():
        file.write_bytes(gzip.compress(raw,compresslevel=4,mtime=0))
    return h


def trial(src,out,tag,scene,driver,control=False):
    info=out/(tag+".json")
    if info.exists():
        raise FileExistsError(tag)
    if not control:
        check(tag[0],scene)
        if driver not in ("candidate","witness"):
            raise ValueError("driver")
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        env=environment(root)
        prepare(src,root/"pin")
        world=root/"worlds/road.wbt"
        world.parent.mkdir()
        world.write_text(compile_world((src/"sim/worlds/stock.wbt").read_text(),scene,control))
        bench=root/"controllers/bench"
        private=bench/"private"
        private.mkdir(parents=True)
        shutil.copyfile(root/"pin/sim/execute.py",private/"execute.py")
        shutil.copyfile(HERE/"drivers"/(driver+".py"),private/"driver.py")
        for name in ("bench.py","road.py"):
            shutil.copyfile(HERE/name,bench/name)
        write(bench/"scene.json",scene)
        (bench/"runtime.ini").write_text(f"[python]\nCOMMAND={sys.executable}\n")
        args=XVFB+[env["WEBOTS_BIN"],"--minimize","--batch","--mode=fast","--no-rendering",
                   "--stdout","--stderr",str(world)]
        row=dict(tag=tag,driver=driver,world=sha(world),inputs={
            str(p.relative_to(bench)):sha(p) for p in bench.rglob("*") if p.is_file()},
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        t=time.perf_counter()
        try:
            r=subprocess.run(args,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=80)
            code,log=r.returncode,r.stdout
        except subprocess.TimeoutExpired as e:
            code,log=-1,e.stdout or b""
        end=time.perf_counter()
        (bench/"webots.log").write_bytes(log.replace(str(root).encode(),b"<work>"))
        row.update(setup_s=t-start,wall_s=end-t,code=code,files={},raw=0,compressed=0)
        for p in sorted(bench.iterdir()):
            if p.is_file() and (p.suffix in (".jsonl",".raw",".log",".json")):
                h=archive(out,p.read_bytes())
                row["files"][p.name]=h
                row["raw"]+=p.stat().st_size
                row["compressed"]+=(out/"blobs"/(h+".gz")).stat().st_size
        if not code and (bench/"score.json").exists():
            row["score"]=json.loads((bench/"score.json").read_text())
        row["archive_s"]=time.perf_counter()-end
        write(info,row)
        if "score" not in row:
            print(log.decode(errors="replace")[-900:])
            for name in ("failure.log","driver.log"):
                if (bench/name).exists():
                    print((bench/name).read_text()[-1000:])
            raise RuntimeError(tag)
        sc=row["score"]
        print(tag,sc["status"],sc["step"],round(row["wall_s"],3),flush=True)
        return row


def init(src,out):
    out.mkdir()
    (out/"blobs").mkdir()
    describe(src,out)
    write(out/"source.json",{str(f.relative_to(HERE)):sha(f)
          for glob in ("*.py","drivers/*.py","scenes/*.json","families/*/*.*","protocol.md")
          for f in sorted(HERE.glob(glob)) if f.name not in ("audit.py","broker.py","plot.py")})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("src",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("batch",choices=["controls","public"])
    args=p.parse_args()
    src,out=args.src.resolve(),args.out.resolve()
    init(src,out)
    if args.batch=="controls":
        for tag,driver,s,expected in CONTROLS:
            r=trial(src,out,tag,s,driver,True)
            assert r["score"]["status"]==expected
    else:
        for rep in range(1,4):
            for i,e in SEEDS:
                for k in "GV":
                    name=f"{k}{i}"
                    scene=json.loads((HERE/"scenes"/(name+".json")).read_text())
                    pair=["candidate","witness"]
                    for driver in pair if rep%2 else reversed(pair):
                        trial(src,out,f"{name}-{driver}-{rep}",scene,driver)
