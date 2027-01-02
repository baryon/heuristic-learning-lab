"""Check the archive. --full starts new workers for the four arms and all forks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score43 import *
from audit43 import audit
from release43 import release
from viewer43 import render


def verify(full):
    stages = ["design","draw"]
    for group in ("IV","TR"):
        stages.extend(m+"-"+a for m in MODES for a in group)
        stages.append(group)
    stages.extend("all-"+str(i+1) for i in chunks())
    stages.extend(["forks","scored","release","audit"])
    times = [seal(stage) for stage in stages]
    require(all(t<u for t,u in zip(times,times[1:])),"chronology")
    freeze()
    draw(True)
    if full:
        run("IV",True)
        run("TR",True)
        forks(True)
    score()
    audit()
    release(False,full)
    render()
    n = N*len(MODES)*len(ARMS)
    k = load(HERE/"summary.json")["X"]["branches"]
    print("T43 verified",n,"runs",k,"forks",(n+k)*(LIMIT+1),"decisions",N*len(MODES),"static")


if __name__=="__main__":
    verify("--full" in sys.argv)
