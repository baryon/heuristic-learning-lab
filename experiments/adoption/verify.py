"""Recompute T42 from sealed records, optionally repeating all isolated executions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scoring import *
from audit42 import audit
from viewer42 import render
from release42 import release


def tags(arms):
    return ["-".join((phase,m,a)) for phase,modes in PHASES.items() for m in modes for a in arms]


def verify(full):
    stages = ["design","draw",*tags("I"),"common",*tags("VLD"),"alternatives","scored","release","audit"]
    times = [seal(stage) for stage in stages]
    require(all(x<y for x,y in zip(times,times[1:])),"sealing order")
    freeze()
    draw(True)
    if full:
        run("I",True)
        run("VLD",True)
    score()
    audit()
    release(False,full)
    render()
    groups = N*sum(map(len,PHASES.values()))
    trials = groups*len(ARMS)
    print("T42 verified",trials,"monitored episodes",trials*(LIMIT+1),"decisions",groups,"static controls")


if __name__=="__main__":
    verify("--full" in sys.argv)
