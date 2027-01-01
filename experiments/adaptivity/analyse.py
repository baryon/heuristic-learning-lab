"""Rebuild observed histories and scores independently of policy execution."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials import *
from operator import itemgetter
from statistics import mean


@lru_cache(None)
def masks():
    tables,_ = eligible()
    index = [[0]*10 for j in range(49)]
    for i,t in enumerate(tables):
        for j,v in enumerate(t):
            index[j][v] |= 1<<i
    return index,(1<<len(tables))-1


def grade(game,schedule,a,r):
    m,s,k = game
    b = J.make(int(s),m)
    require(b.case_id==k and [[j,b.table[j]] for j in b.exposed]==schedule["initial"],"wrong trial")
    index,possible = masks()
    for j,z in schedule["initial"]:
        possible &= index[j][z]
    steps = []
    require(len(r["actions"])==len(r["wall_us"])<=5,"timings")
    if not r["error"]:
        require(r["mode"]=="seccomp" and len(r["actions"])==5 and len(r["observed"])==4,"runtime")
    for n in range(5):
        if n>=len(r["actions"]):
            steps.append(dict(exact=False,unseen=0,wins=False,points=0,hits=0,left=None,errors=1))
            continue
        (proposed,t,y),reason = r["actions"][n]
        require(0<=proposed<49 and proposed not in b.exposed and isinstance(reason,str),"decision")
        require(len(t)==49 and all(0<=z<=9 for z in t) and len(y)==7 and all(0<=z<=6 for z in y),"shape")
        require(all(t[j]==b.table[j] for j in b.exposed) and possible,"contradiction")
        hits = J.hits(b.table,b.goals,y)
        unseen = sum(t[j]==b.table[j] for j in range(49) if j not in b.exposed)
        steps.append(dict(exact=tuple(t)==b.table,unseen=unseen,wins=hits>=6,points=100*hits//7,
                          hits=hits,left=possible.bit_count(),errors=0))
        if n<4:
            j,z = r["observed"][n]
            require(j==(proposed if a=="A" else schedule[a][n]) and z==b.table[j],"routing")
            b.step([j,t,y])
            possible &= index[j][z]
    return steps


@lru_cache(None)
def resamples(n):
    rng = random.Random(4001)
    ix = tuple(range(n))
    return [itemgetter(*rng.choices(ix,k=n)) for _ in range(10000)]


def paired(x,y,key,denom):
    diffs = [u[key]-v[key] for u,v in zip(x,y,strict=True)]
    n = len(diffs)
    if min(diffs)==max(diffs):
        bounds = [sum(diffs)]*2
    else:
        totals = sorted(sum(f(diffs)) for f in resamples(n))
        bounds = [totals[249],totals[9749]]
    return dict(better=sum(t>0 for t in diffs),worse=sum(t<0 for t in diffs),net=sum(diffs),
                pp=sum(diffs)*100/(n*denom),ci=[v*100/(n*denom) for v in bounds],
                halves=[sum(diffs[k:k+n//2]) for k in (0,n//2)])


def describe(all_frames,n):
    seq = [r[n] for r in all_frames]
    d = {k:sum(r[k] for r in seq) for k in ("exact","unseen","wins","points","hits","errors")}
    valid = [r for r in all_frames if not r[n]["errors"]]
    d.update(unseen_total=len(seq)*(47-n),unique=sum(s["left"]==1 for s in seq),
             missed=sum(s["left"]==1 and not s["exact"] for s in seq),
             guessed=sum(s["left"]>1 and s["exact"] for s in seq if s["left"] is not None),
             bits=mean(math.log2(r[0]["left"]/r[n]["left"]) for r in valid) if valid else None,
             wrong_but_won=sum(s["wins"] and not s["exact"] for s in seq),
             exact_but_lost=sum(s["exact"] and not s["wins"] for s in seq))
    return d


def timing(values):
    seq = sorted(values)
    return dict(median=seq[len(seq)//2],p95=seq[math.ceil(.95*len(seq))-1],maximum=max(seq),
                sum_us=sum(seq)) if seq else {}


def analysis(write=False):
    for a in ARMS:
        stamp("trials-"+a)
    games = load(HERE/"cases.json")
    plans = load(HERE/"plans.json")
    raw = {a:load(filename(a)) for a in ARMS}
    scores = {a:[grade(g,p,a,r) for g,p,r in zip(games,plans,raw[a],strict=True)] for a in ARMS}
    costs = {a:dict(eval_us=timing([v for r in rec for v in r["wall_us"]]),
                    cold_us=timing([r["cold_us"] for r in rec]),
                    failures=sum(bool(r["error"]) for r in rec)) for a,rec in raw.items()}
    costs["plan_us"] = timing([p["plan_us"] for p in plans])
    for p,group in zip(plans,zip(*raw.values(),strict=True),strict=True):
        actions = [r["actions"] for r in group if r["actions"]]
        if actions:
            require(all(t[0]==actions[0][0] for t in actions),"same start")
            require(actions[0][0][0][0]==p["P"][0],"initial probe")
        # While two conditions have seen the same set, their programs must agree.
        seen = {}
        for r in group:
            for n,act in enumerate(r["actions"]):
                key = tuple(sorted(j for j,v in r["observed"][:n]))
                require(seen.setdefault(key,act)==act,"different action under identical evidence")
    result = dict(costs=costs)
    for i,m in enumerate(MODES):
        sl = slice(i*N,(i+1)*N)
        result[m] = {}
        for n in SIZES:
            row = {a:describe(scores[a][sl],n) for a in ARMS}
            seq = {a:[r[n] for r in scores[a][sl]] for a in ARMS}
            comparisons = {}
            for x,y in ("AP","AF","AR","PF","PR"):
                comp = {key:paired(seq[x],seq[y],key,d) for key,d in
                        (("exact",1),("wins",1),("unseen",47-n))}
                paths = [(tuple(j for j,v in u["observed"][:n]),tuple(j for j,v in v["observed"][:n]))
                         for u,v in zip(raw[x][sl],raw[y][sl]) if min(len(u["observed"]),len(v["observed"]))>=n]
                comp["ordered_different"] = sum(u!=v for u,v in paths)
                comp["set_different"] = sum(set(u)!=set(v) for u,v in paths)
                comparisons[x+"-"+y] = comp
            row["comparisons"] = comparisons
            result[m][str(n)] = row
            print(m,n,[row[a]["exact"] for a in ARMS],comparisons["A-P"]["exact"],flush=True)
    for name,data in (("scores",scores),("summary",result)):
        f = HERE/(name+".json")
        if write:
            obj(f,data)
        require(load(f)==data,name)
    stamp("scored",[HERE/"scores.json",HERE/"summary.json"])


if __name__=="__main__":
    analysis("--record" in sys.argv)
