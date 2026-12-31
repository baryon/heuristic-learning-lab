"""Paired test for HaochenZhao/myjepa, run from repo root on Linux.
Place this file next to scene.py. Use the RGB dependencies from the README.
The CSV-like counts are computed only after all paired observations are saved.
"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"
import hashlib, json, time, sys
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
from scene import TASKS
from jointed.layout import sample
from rgb import camera, vision, calibration
from rgb.sim import run
from rgb.evaluate import FILES
import numpy, mujoco

N=50
ROOT=2138156935421755597
PLAN=[(0,0),(2,0),(5,0),(-5,0),(5,5)]
def one(job):
    j, i, actual, assumed = job
    task = TASKS[i]
    seed = (ROOT << 36) | (j << 4) | (i << 1) | 1
    cfg = sample(task, "test", seed)
    camera.Y = calibration.Y + actual
    vision.Y = calibration.Y + assumed
    record = dict(task=task, case=j, seed=str(seed), camera_delta_mm=actual, policy_delta_mm=assumed)
    try:
        r=run(cfg)
        return dict(**record, **r)
    except ValueError as e:
        return dict(**record, ok=False, errors=[repr(e)])
def hashes():
    return {p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in FILES}
if __name__ == "__main__":
    camera.compile_native()
    start=time.monotonic()
    jobs=[(j,i,dx,ca) for j in range(N) for dx,ca in PLAN for i in range(len(TASKS))]
    meta=dict(root=str(ROOT),tasks=TASKS,N=N,plan=PLAN,files=hashes(),python=sys.version,numpy=numpy.__version__,mujoco=mujoco.__version__)
    Path("paired_plan.json").write_text(json.dumps(meta,indent=2))
    count=Counter()
    with open("paired.jsonl","x") as f,get_context("fork").Pool(8) as pool:
        for k,r in enumerate(pool.imap(one,jobs,chunksize=1),1):
            print(json.dumps(r,allow_nan=False),file=f,flush=True)
            count[r['camera_delta_mm'],r['policy_delta_mm'],r['task']]+=int(r['ok'])
            if k%50==0: print(k,round(time.monotonic()-start,2),flush=True)
    assert hashes()==meta['files'] and k==len(jobs)
    for dx,ca in PLAN:
        print(dx,ca,{t:count[dx,ca,t] for t in TASKS})
