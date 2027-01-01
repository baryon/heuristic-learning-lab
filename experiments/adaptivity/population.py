"""Post-hoc census for one stress device. No results of this program go to a trial."""
from pathlib import Path
import subprocess
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials import *


def groups():
    out = []
    for j,k in itertools.combinations(CENTER,2):
        subsets = {}
        for table in eligible()[0]:
            subsets.setdefault((table[j],table[k]),[]).append(table)
        for (u,v),tables in sorted(subsets.items()):
            out.append((j,k,u,v,tables))
    return out


def width(tables,positions):
    return len({tuple(t[j] for j in positions) for t in tables})


def solve(parts):
    lines = [str(len(parts))]
    for j,k,_,_,tables in parts:
        lines.append(f"{j} {k} {len(tables)}")
        lines.extend(bytes(x+48 for x in t).decode("ascii") for t in tables)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"ceiling"
        subprocess.run(["g++","-std=c++17","-O3","-Wall","-Wextra","-fopenmp",
                        HERE/"ceiling.cpp","-o",exe],check=True)
        output = subprocess.run([exe],input="\n".join(lines)+"\n",capture_output=True,text=True,check=True)
    rows = iter(output.stdout.splitlines())
    result = []
    for j,k,_,_,tables in parts:
        group = []
        for n in SIZES:
            maximum,leaves,*probes = map(int,next(rows).split())
            require(len(probes)==n and len({j,k,*probes})==n+2,"witness length")
            require(maximum==width(tables,probes) and 0<leaves<=math.comb(47,n),"witness")
            group.append(dict(max=maximum,plan=probes,leaves=leaves))
        result.append(group)
    require(next(rows,None) is None,"extra result")
    return result


def enumerate_adaptive(job):
    part,verification = job
    j,k,u,v,tables = part
    initial = [(j,u),(k,v)]
    # The same policy code ranks all 7,056 candidate tables, never the eligible subset.
    pool0 = respond(initial)
    result = [dict(a=0,distinct=0,unique=0) for _ in SIZES]

    def branch(remaining,compatible,unknown,depth):
        forecast,request = frozen.prediction(compatible,unknown)
        truth = tuple(forecast)
        if depth>=2:
            row = result[depth-2]
            row["a"] += int(truth in remaining)
            row["distinct"] += 1
            row["unique"] += int(len(remaining)==1)
        for t in remaining:
            if t in verification:
                require(verification[t][depth]==[request,forecast],"A vs RGB")
        if depth==4:
            return
        branches = {}
        for t in remaining:
            branches.setdefault(t[request],[]).append(t)
        new = [j for j in unknown if j!=request]
        for val,left in branches.items():
            subset = [t for t in compatible if t[request]==val]
            branch(left,subset,new,depth+1)

    branch(tables,pool0,[x for x in range(49) if x not in (j,k)],0)
    return result


def census(write=False,recompute=True):
    stamp("scored")
    parts = groups()
    all_cases = load(HERE/"cases.json")[:N]
    verify = {}
    for (m,s,_),r in zip(all_cases,load(filename("A"))[:N],strict=True):
        require(m=="stress","pressure only")
        b = J.make(int(s),m)
        first,second = sorted(b.exposed)
        key = (first,second,b.table[first],b.table[second])
        if not r["error"]:
            verify.setdefault(key,{})[b.table] = [x[:2] for x,_ in r["actions"]]
    location = HERE/"population.json"
    counts = {str(n):dict(A=0,perfect_adaptive_decoder=0,unique=0,preplanned_ceiling=0) for n in SIZES}
    if recompute:
        bounds = solve(parts)
        print(len(parts),"nonempty initial classes, fixed-design optima computed",flush=True)
        jobs = [(p,verify.get(p[:4],{})) for p in parts]
        with pool() as workers:
            actual = list(workers.map(enumerate_adaptive,jobs,chunksize=3))
    else:
        original = load(location)["groups"]
        bounds = [row["best"] for row in original]
        actual = [row["adaptive"] for row in original]
    data = []
    for part,opts,act in zip(parts,bounds,actual,strict=True):
        j,k,u,v,tables = part
        require(len(act)==len(opts)==len(SIZES),"budgets")
        data.append(dict(initial=[[j,u],[k,v]],size=len(tables),best=opts,adaptive=act))
        for n,r,t in zip(SIZES,opts,act):
            witness = r["plan"]
            require(width(tables,witness)==r["max"] and len({j,k,*witness})==2+n,"fixed witness")
            require(0<=t["a"]<=t["distinct"]<=len(tables) and 0<=t["unique"]<=t["distinct"],"counts")
            c = counts[str(n)]
            c["A"] += t["a"]
            c["perfect_adaptive_decoder"] += t["distinct"]
            c["unique"] += t["unique"]
            c["preplanned_ceiling"] += r["max"]
    total = sum(len(p[-1]) for p in parts)
    require(total==36*len(eligible()[0]),"census")
    record = dict(total=total,counts=counts,groups=data)
    if write:
        obj(location,record)
    require(load(location)==record,"population bound")
    stamp("population",[location])
    print(total,counts)


if __name__=="__main__":
    census("--record" in sys.argv)
