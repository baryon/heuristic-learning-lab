"""Verify every archived trajectory. --full executes fresh workers and offline batches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score44 import *
from audit44 import audit
from release44 import release
from viewer44 import render


def verify(full):
    stages = ["design","draw"]
    for group in ("VIT","SW"):
        stages.extend(m+"-"+a for m in MODES for a in group)
        stages.append(group)
    stages.extend(m+"-all-"+str(i+1) for m,i in blocks())
    stages.extend(["forks","scored","release","audit"])
    times = [seal(stage) for stage in stages]
    require(all(t<u for t,u in zip(times,times[1:])),"stage order")
    freeze()
    draw(True)
    if full:
        run("VIT",True)
        run("SW",True)
        forks(True)
    score()
    audit()
    release(False,full)
    render()
    n = N*len(MODES)*len(ARMS)
    info = load(HERE/"summary.json")
    k = sum(info[m]["alternatives"] for m in MODES)
    print("T44 verified",n,"runs",k,"alternatives",(n+k)*(LIMIT+1),"decisions",N*len(MODES),"static")


if __name__=="__main__":
    verify("--full" in sys.argv)
