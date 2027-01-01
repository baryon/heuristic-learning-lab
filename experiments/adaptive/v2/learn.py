"""Build and check the self-contained trainer without any task data."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
FLAGS = ["c++","-std=c++17","-O3","-fopenmp","-ffp-contract=off"]


def train():
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp)/"fit"
        start = time.monotonic()
        subprocess.run([*FLAGS,ROOT/"train.cpp","-o",exe],check=True)
        begin = time.monotonic()
        result = subprocess.check_output([exe],cwd=temp,env={},text=True)
        end = time.monotonic()
    rows = [json.loads(line) for line in result.splitlines()]
    assert len(rows)==9 and all(len(r["weights"])==176 and r["days"]==n for n,r in enumerate(rows,1))
    dest = ROOT/"model.jsonl"
    if "--record" in sys.argv:
        with dest.open("x") as f:
            f.write(result)
        with (ROOT/"training.json").open("x") as f:
            json.dump(dict(compiler=subprocess.check_output(["c++","--version"],text=True).splitlines()[0],
                           compile_s=begin-start,fit_s=end-begin,flags=FLAGS),f,indent=2)
            f.write("\n")
    assert dest.read_text()==result
    for r in rows:
        print(r["days"],round(r["train_rmse"],4),round(r["holdout_rmse"],4))
    print("training seconds",round(end-begin,3))


if __name__=="__main__":
    train()
