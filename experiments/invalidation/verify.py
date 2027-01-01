"""Audit the archive. --full replays all isolated workers and guarded acceptance batches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics41 import *
from audit41 import diagnose
from viewer import render
from release import release


def verify(full):
    stages = ["program","design","draw","offline-draw",
              *("run-"+a+m for a in ARMS for m in MODES),"scored","release","audit"]
    times = [seal(stage) for stage in stages]
    require(all(x<y for x,y in zip(times,times[1:])),"sealing order")
    prepare()
    offline(draw(True),True)
    if full:
        evaluate(True)
    collect()
    diagnose()
    release(False,full)
    render()
    print("T41 verified",N*len(ARMS)*len(MODES),"monitored episodes",N*len(MODES),"static controls")


if __name__=="__main__":
    verify("--full" in sys.argv)
