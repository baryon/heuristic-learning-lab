"""Check the T40 archive without drawing replacements. --full reruns all workers and both searches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyse import *
from population import census
from audit import inspect
from viewer import render


def verify(full):
    order = ["design","draw","plans",*("trials-"+a for a in ARMS),"scored","population","audit"]
    times = [stamp(tag) for tag in order]
    require(all(x<y for x,y in zip(times,times[1:])),"sealing order")
    stamp("design",locked())
    schedules(check=True)
    if full:
        evaluate(check=True)
    analysis()
    census(recompute=full)
    if full:
        inspect()
    render()
    print("T40 verified",2*N*len(ARMS),"trials",2*N*len(ARMS)*len(SIZES),"budget outcomes")


if __name__=="__main__":
    verify("--full" in sys.argv)
