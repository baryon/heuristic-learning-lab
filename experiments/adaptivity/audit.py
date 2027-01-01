"""Independent unpruned check, and a descriptive breakdown of unused distinct responses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from population import *


def unpruned(pop):
    expected = {}
    for g in pop["groups"]:
        key = tuple(itertools.chain.from_iterable(g["initial"]))
        expected[key] = [g["size"]]+[b["max"] for b in g["best"]]
    # Rebuild inputs without the search program's group construction or prior.used_cases.
    old = {tuple(t) for t in load(PREV/"history.json")}
    old.update(J.make(s,"standard").table for s in [*range(20),39])
    for f in sorted(PREV.glob("rep?/cases/*.json")):
        old.update(tuple(bytes.fromhex(t)) for m,s,t in load(f)["cases"])
    available = set(J.population())-old
    require(len(available)==4848 and available==set(eligible()[0]),"sampling frame")
    text = "\n".join("".join(map(str,t)) for t in sorted(available))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"crosscheck"
        subprocess.run(["g++","-Wall","-Wextra","-Werror","-std=c++17","-O3","-fopenmp",
                        HERE/"crosscheck.cpp","-o",exe],check=True)
        values = subprocess.run([exe],input=text,text=True,capture_output=True,check=True)
    count = 0
    for line in values.stdout.splitlines():
        row = list(map(int,line.split()))
        require(expected.pop(tuple(row[:4]))==row[4:8],"independent optimum")
        require(row[8]==sum(math.comb(47,q) for q in SIZES),"search incomplete")
        count += row[8]
    require(not expected,"missing optima")
    return count


@lru_cache(None)
def catalogue():
    return set(J.population()),set(eligible()[0])


def breakdown(part):
    x,y,u,v,truth = part
    shipped,possible = catalogue()
    # Only the subset compatible with a path shares its observation sequence.
    nodes = [(truth,[(x,u),(y,v)])]
    data = []
    for n in range(5):
        new = []
        d = dict(correct=0,outside_factory=0,excluded=0)
        for current,known in nodes:
            unseen = sorted(set(range(49))-set(dict(known)))
            t,j = frozen.prediction(respond(known),unseen)
            t = tuple(t)
            if t in possible:
                require(t in current,"unreachable estimate")
                d["correct"] += 1
            elif t in shipped:
                d["excluded"] += 1
            else:
                d["outside_factory"] += 1
            if n<4:
                sub = {}
                for table in current:
                    sub.setdefault(table[j],[]).append(table)
                new.extend((tables,known+[(j,val)]) for val,tables in sub.items())
        nodes = new
        if n in SIZES:
            data.append(d)
    return data


def inspect(write=False):
    stamp("population")
    pop = load(HERE/"population.json")
    count = unpruned(pop)
    print("unpruned combinations",count,flush=True)
    totals = {str(q):dict(correct=0,outside_factory=0,excluded=0) for q in SIZES}
    with pool() as workers:
        for g,rows in zip(pop["groups"],workers.map(breakdown,groups(),chunksize=4),strict=True):
            for n,f,expected in zip(SIZES,rows,g["adaptive"],strict=True):
                require(f["correct"]==expected["a"] and sum(f.values())==expected["distinct"],"adaptive")
                for k,x in f.items():
                    totals[str(n)][k] += x
    result = dict(unpruned=count,paths=totals)
    f = HERE/"audit.json"
    if write:
        obj(f,result)
    require(result==load(f),"audit")
    stamp("audit",[f,HERE/"audit.py",HERE/"crosscheck.cpp"])
    print(totals)


if __name__=="__main__":
    inspect("--record" in sys.argv)
