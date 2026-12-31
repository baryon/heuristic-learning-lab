"""Check the archived T13 evidence and score both authors' submissions."""
import argparse
import ast
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import GROUPS, REC, ROOT, ROLES, as_csv, digest, load, plan, require, results, save
from fixed import OLD, compatible, bounds, static
from world import DIGITS, N, logs, observe, orders, tapes


def evidence():
    times = []
    for i,names in enumerate(GROUPS):
        lock = load(REC/f"lock{i}.json")
        times.append(lock["time"])
        roots = [ROOT] if not i else [REC/r for r in ROLES]
        expected = {str((p/n).relative_to(ROOT)):digest(p/n) for p in roots for n in names}
        require(expected==lock["hashes"],("stage",i))
    seed = load(REC/"seed.json")
    times.append(seed["time"])
    require(all(a<b for a,b in zip(times,times[1:])),"phase order")
    for file,rows in zip(("first","later"),logs()):
        require((ROOT/f"{file}.csv").read_bytes()==as_csv(rows),file)
    for r in ROLES:
        for i in (1,2):
            require((REC/r/f"result{i}.csv").read_bytes()==results(r,i),(r,i))
    return seed["seed"]


def probes(role,i):
    return [(x["tape"],observe(x["tape"],True)) for x in plan(role,i)]


def hits(a,b):
    return sum(x==y for x,y in zip(a,b,strict=True))


def first_rule(t,role):
    # Independent transcription of the authors' first written alternatives.
    pos = {tool:i for i,tool in enumerate(DIGITS)}
    readings = ""
    last = 0
    for tool in t:
        old = pos[tool]
        readings += str(old)
        exceptional = old>=3 and last>=3
        dest = (old if role=="C" else 1) if exceptional else 0
        for x,j in pos.items():
            if dest<=j<old:
                pos[x] += 1
        pos[tool] = dest
        last = old
    return readings


def grade_plans(role):
    first,later = logs()
    p1,p2 = probes(role,1),probes(role,2)
    for t,y in first:
        require(first_rule(t,role)==y==static(t,OLD),("first",role,t))
    for x in plan(role,1):
        require(static(x["tape"],OLD)==x["primary"] and
                first_rule(x["tape"],role)==x["rival"],("first forecast",role))
    parts = dict(first=first, later=later, first_probes=p1, second_probes=p2, first_plus_probes=first+p1,
                 first_plus_later=first+later, second_input=first+p1+later, all_rows=first+p1+later+p2)
    counts = {key:len(compatible(rows)) for key,rows in parts.items()}
    rows = []
    for i in (1,2):
        for item in plan(role,i):
            a,b,t = item["primary"],item["rival"],item["tape"]
            y = observe(t,True)
            rows.append(dict(**item,observed=y,primary_hits=hits(a,y),rival_hits=hits(b,y),
                             fixed_count=len(compatible([(t,y)])),different=a!=b,
                             old_excluded=observe(t,False)!=y))
    return dict(candidates=counts,probes=rows)


def source(role,name):
    p = REC/role/(name+".py")
    code = p.read_bytes()
    require(len(code)<=8000,p)
    tree = ast.parse(code)
    require(not any(isinstance(x,(ast.Import,ast.ImportFrom)) for x in ast.walk(tree)),p)
    # Source of both submissions was reviewed before execution. This is not a sandbox.
    scope = {"__name__":role+"_"+name}
    exec(compile(tree,str(p),"exec"),scope)
    return scope


def compute(fn,t):
    a = fn(t)
    require(isinstance(a,str) and len(a)==len(t) and set(a)<=set(DIGITS),(t,a))
    return a


def measure(fn,repaired,long,seen):
    small = {}
    stages = []
    for short,seq in ((True,tapes(7)),(False,long)):
        count = correct = positions = exact = unseen = excluded = 0
        example = None
        for t in seq:
            y = observe(t,repaired)
            a = compute(fn,t)
            for j in range(1,len(t)):
                pre = t[:j]
                if j<=7:
                    if pre not in small:
                        small[pre] = compute(fn,pre)
                    v = small[pre]
                else:
                    v = compute(fn,pre)
                require(v==a[:j],("noncausal",t,j,v,a))
            count += 1
            correct += hits(a,y)
            positions += len(t)
            exact += a==y
            if t in seen:
                excluded += 1
            else:
                unseen += a==y
            if a!=y and example is None:
                example = dict(tape=t,truth=y,prediction=a)
        stages.append(dict(orders=count,correct=exact,hits=correct,positions=positions,
                           unseen_correct=unseen,unseen=count-excluded,first_error=example))
    return dict(short=stages[0],long=stages[1])


def grade(role,long):
    first,later = logs()
    inputs = first+probes(role,1)+later
    both = inputs+probes(role,2)
    seen = {t[:7] for t,_ in both if len(t)>=7}
    out = grade_plans(role)
    out["first_rival"] = measure(lambda t:first_rule(t,role),True,long,seen)
    forecast = source(role,"forecast")
    for name in ("primary","rival"):
        fn = forecast[name]
        matches = sum(compute(fn,t)==y for t,y in inputs)
        require(all(compute(fn,r["tape"])==r[name] for r in plan(role,2)),name)
        out[name] = dict(prior_count=len(inputs),prior_fit=matches,**measure(fn,True,long,seen))
    # Additional check suggested by the two stage-2 submissions.
    hist = [0]*9
    for t in tapes(8):
        gap = 8-hits(forecast["primary"](t),forecast["rival"](t))
        hist[gap] += 1
    out["gap8"] = hist
    skill = source(role,"skill")
    tape = skill["PROBE"]
    require(isinstance(tape,str) and len(tape)<=8 and set(tape)<=set(DIGITS),"probe")
    out["probe"] = tape
    for value,key in enumerate(("original","repaired")):
        slots = observe(tape,value)
        fn = lambda t:skill["predict"](slots,t)
        out[key] = dict(slots=slots,**measure(fn,value,long,seen))
    return out


def report():
    long = list(orders(evidence()))
    require(len(long)==N,"long")
    old = measure(lambda t:observe(t,False),True,long,set())
    return dict(baseline=old,best=bounds(),**{r:grade(r,long) for r in ROLES})


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    archive,summary = ROOT/"archive.json",ROOT/"summary.json"
    if not args.seal:
        require(load(archive)==manifest(),"archive")
    data = report()
    if args.seal:
        save(summary,data)
        save(archive,manifest())
    require(load(summary)==data,"summary")
    for role in ROLES:
        for x in ("primary","rival","original","repaired"):
            entry = data[role][x]
            print(role,x,"complete",entry["short"]["correct"],entry["long"]["correct"])
