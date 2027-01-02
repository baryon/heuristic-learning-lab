"""Post hoc bounds at the fixed decision time, calculated from saved fork outcomes."""
from fractions import Fraction
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan43 import *


def bounds(write=False):
    seal("scored")
    x = load(HERE/"scores.json")["X"]
    s = load(HERE/"summary.json")["X"]
    n = late = exact = recovered = upper = 0
    directed,uniform = [],[]
    for v,t,f in zip(x["V"],x["T"],x["forks"],strict=True):
        b = f["alternatives"]
        require(not any(z[4] for z in b),"incomplete alternatives")
        if b:
            n += 1
            exact += int(v["correct16"] or any(z[2] for z in b))
        else:
            late += int(v["correct16"])
        recovered += int(t["correct16"])
        upper += max([v["score"]]+[z[1] for z in b])
        avg = Fraction(sum(z[1] for z in b),len(b)) if b else v["score"]
        uniform.append(float(t["score"]-avg))
        directed.append(t["score"]-v["score"])
    out = dict(with_choice=n,exact_with_choice=exact,exact_without_choice=late,
               max_exact=exact+late,T_exact=recovered,max_mean_score=upper/N)
    require(out["max_mean_score"]==s["best"]["score"] and recovered<=exact+late,"bounds")
    rng = random.Random(4301)
    samples = [[],[]]
    for _ in range(10000):
        idx = [int(rng.random()*N) for i in range(N)]
        for values,boot in zip((directed,uniform),samples):
            boot.append(sum(values[i] for i in idx)/N)
    for boot,reference in zip(samples,(s["pairs"]["TV"],s["uniform"]["T_minus"])):
        boot.sort()
        require(all(abs(x-y)<1e-9 for x,y in zip((boot[249],boot[9749]),reference["ci"])),"interval")
    f = HERE/"bounds.json"
    if write:
        obj(f,out)
    require(load(f)==out,"bounds")
    print("T43 alternative bounds",out,"paired intervals recomputed")


if __name__=="__main__":
    bounds("--record" in sys.argv)
