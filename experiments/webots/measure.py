"""One complete cold-start calibration, writing a new result directory only."""
from pathlib import Path
import argparse
import datetime
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT, REV, pins, prepare, sha, verify

CONFIG = dict(LIBGL_ALWAYS_SOFTWARE="1", LP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="1",
              QT_QPA_PLATFORM="xcb", LANG="C.UTF-8", PYTHONNOUSERSITE="1")
XVFB = ["xvfb-run", "-a", "-s", "-screen 0 1280x800x24 -nolisten tcp"]
ORDER = [(0, "block"), (0, "double")] + [
    (i, k) for i in range(1, 6) for k in (("block", "double") if i % 2 else ("double", "block"))
]


def write(path, data):
    with path.open("x") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
        f.write("\n")


def command(cmd, env, cwd=None):
    return subprocess.check_output(cmd, cwd=cwd, env=env, text=True, stderr=subprocess.STDOUT)


def environment(root):
    env = {k:os.environ[k] for k in ("WEBOTS_BIN","PATH","LD_LIBRARY_PATH") if k in os.environ}
    for k in ("HOME","TMPDIR","XDG_RUNTIME_DIR"):
        p = root/k.lower()
        p.mkdir(mode=0o700)
        env[k] = str(p)
    return dict(env, **CONFIG)


def describe(src, out):
    verify(src)
    import cv2
    import numpy
    if sys.version_info[:2] != (3,9) or numpy.__version__ != "2.0.2" or cv2.__version__ != "4.11.0":
        raise ValueError("expected Python 3.9 and pinned dependencies")
    with tempfile.TemporaryDirectory() as d:
        env = environment(Path(d))
        sim = Path(env["WEBOTS_BIN"]).resolve()
        info = command(XVFB+[str(sim),"--version"],env)
        if "R2027a" not in info:
            raise ValueError(info)
        glx = shutil.which("glxinfo") or shutil.which("glxinfo.x86_64-linux-gnu")
        gl = command(XVFB+[glx,"-B"],env)
        if "llvmpipe" not in gl:
            raise ValueError(gl)
        check = command([sys.executable,"-B","check.py"],env,src)
        if check != (ROOT/"check.log").read_text():
            raise ValueError("historical checks changed")
        config = dict(upstream=REV, python=sys.version, numpy=numpy.__version__,
            cv2=cv2.__version__, opencv="4.11.0.86", webots=info.strip(),
            gl=[s for s in gl.splitlines() if s.startswith(("OpenGL","    Device:","    Accelerated:"))],
            kernel=platform.release(), system=platform.machine(),
            cpu=next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                     if line.startswith("model name")), cpus=len(os.sched_getaffinity(0)),
            distro=next(line for line in Path("/etc/os-release").read_text().splitlines()
                        if line.startswith("PRETTY_NAME=")), display=XVFB, settings=CONFIG,
            concurrency=1, seed=32005011, world_seed=42,
            executables={p.name:sha(p) for p in (Path(sys.executable).resolve(),
                sim, sim.parent/"bin/webots-bin", Path(shutil.which("Xvfb")), Path(glx))},
            scripts={p:sha(ROOT/p) for p in ("measure.py","guard.py","build.py","protocol.md","pinned.sha256")})
        write(out/"environment.json", config)


def size(folder):
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


def archive(src, base, out, row, stdout):
    # Deduplicate immutable raw bodies. Keep independent command timings for every run.
    data = base/"data/hl6"
    body = data/"Z00"
    files = [base/"webots.log",data/"driver.log",data/"scores.jsonl",body/"actions.csv",
             body/"trajectory.csv",body/"000.png"]
    if row["rep"]:
        files += [body/"rgb.raw",body/"ticks.jsonl"]
    row.update(raw_bytes=size(base), files={}, compressed_bytes=0, added_bytes=0)
    for p in files:
        raw = p.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        dest = out/"blobs"/(h+".gz")
        if not dest.exists():
            dest.write_bytes(gzip.compress(raw, compresslevel=4, mtime=0))
            row["added_bytes"] += dest.stat().st_size
        row["compressed_bytes"] += dest.stat().st_size
        row["files"][p.name] = h
    check = {"worlds/road.wbt":"sim/worlds/stock.wbt","data/hl6/driver.py":"drivers/hl6.py"}
    for k,v in check.items():
        if sha(base/k) != pins()[v]:
            raise ValueError("input changed "+v)
    row["deployed"] = {p:sha(base/p) for p in list(check)+["execute.py","controllers/bench/bench.py","plan.json"]}
    plan = json.loads((base/"plan.json").read_text())
    original = json.loads((src/"sim/plans"/(row["route"]+".json")).read_text())
    assert plan == original
    assert json.loads((base/"job.json").read_text()) == dict(name="hl6",cases=[["block",0]])
    row["score"] = json.loads((data/"scores.jsonl").read_text())
    row["output"] = stdout.splitlines()[-1]


def run(src, out, rep, route):
    start = time.perf_counter()
    tag = f"{rep}-{route}"
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        env = environment(root)
        cwd = root/"lab"
        prepare(src, cwd, bool(rep))
        args = [sys.executable,"-B","run.py","hl6",route,"Z00"]
        row = dict(rep=rep,route=route,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        t0 = time.perf_counter()
        r = subprocess.run(XVFB+args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        t1 = time.perf_counter()
        row.update(setup_s=t0-start, wall_s=t1-t0, returncode=r.returncode)
        try:
            if r.returncode:
                raise RuntimeError(r.stdout)
            base, = (cwd/"runs").iterdir()
            archive(src,base,out,row,r.stdout)
        except Exception:
            shutil.copytree(cwd/"runs",out/("failure-"+tag),dirs_exist_ok=True)
            write(out/(tag+".failure.json"),dict(**row,log=r.stdout))
            raise
        row["archive_s"] = time.perf_counter()-t1
        write(out/(tag+".json"),row)
        print(tag,row["score"]["status"],row["score"]["frames"],round(row["wall_s"],3),
              row["raw_bytes"],row["compressed_bytes"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    SRC = args.checkout.resolve()
    result = args.output.resolve()
    result.mkdir()
    (result/"blobs").mkdir()
    describe(SRC,result)
    for rep,route in ORDER:
        run(SRC,result,rep,route)
