"""Replay T14 submissions and evaluate each cabinet on the entire short population."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import (REC, ROOT, ROLES, ACTIONS, DEPENDENCY, check, valid, dump, load,
                     digest, csv_data, files, forecasts, plan, source)
from world import UNITS, factory, read, label, short, long

sys.path.insert(0,str(DEPENDENCY.parent))
from fixed import compatible, OLD


def evidence():
    dates = []
    for i in range(3):
        data = load(REC/f"lock{i}.json")
        dates.append(data["time"])
        check(data["hashes"]==files(i),("lock",i))
    seed = load(REC/"seed.json")
    dates.append(seed["time"])
    check(all(a<b for a,b in zip(dates,dates[1:])),dates)
    info = load(REC/"factory.json")
    types,rows = factory(info["seed"])
    check(types==info["types"] and csv_data(rows)==(ROOT/"logs.csv").read_bytes(),"factory")
    for role in ROLES:
        items = forecasts(role)
        check(items==load(REC/role/"forecasts.json"),role)
        ans = [(r["unit"],r["tape"],read(r["tape"],types[r["unit"]])) for r in items]
        check(csv_data(ans)==(REC/role/"result.csv").read_bytes(),"probe results")
    return types,rows,seed["seed"]


def methods(role):
    guess = source(role,"guess")
    deploy = source(role,"skill")
    final = load(REC/role/"actions.json")
    check(sorted(final)==list(UNITS) and set(final.values())<=set(ACTIONS),role)
    return dict(primary=guess["primary"],rival=guess["rival"],final=deploy["predict"]),plan(role),final


def predict(fn,u,t):
    ans = fn(u,t)
    check(valid(ans,len(t)),(u,t,ans))
    return ans


def measure(fn,u,population,seen):
    cache = {}
    scores = {}
    for length,rows in population.items():
        count = exact = hits = total = unseen = unseen_correct = 0
        error = None
        for t,y in rows:
            a = predict(fn,u,t)
            for j in range(1,len(t)):
                p = t[:j]
                if j<=7:
                    if p not in cache:
                        cache[p] = predict(fn,u,p)
                    v = cache[p]
                else:
                    v = predict(fn,u,p)
                check(v==a[:j],("prefix",u,t,a,v))
            count += 1
            exact += a==y
            hits += sum(x==w for x,w in zip(a,y,strict=True))
            total += len(t)
            if t not in seen:
                unseen += 1
                unseen_correct += a==y
            if a!=y and error is None:
                error = dict(tape=t,observed=y,prediction=a)
        scores[length] = dict(n=count,correct=exact,positions=total,hits=hits,
                              unseen=unseen,unseen_correct=unseen_correct,first_error=error)
    return scores


def unit_score(u,kind,logs,items,population):
    choices = compatible(logs)
    out = dict(kind=kind,action=label(kind),fixed=len(choices),default=OLD in choices,
               initial_rule=choices[0] if len(choices)==1 else None)
    old = lambda _,t:read(t,"standard")
    out["baseline"] = measure(old,u,population,{t for t,y in logs})
    for role,(functions,planned,decision) in items.items():
        tests = [(t,read(t,kind)) for t in planned[u]["tests"]]
        seen = {t[:7] for t,_ in logs+tests if len(t)>=7}
        stats = {}
        for name,fn in functions.items():
            fit = sum(predict(fn,u,t)==y for t,y in logs)
            exact = sum(predict(fn,u,t)==y for t,y in tests)
            stats[name] = dict(fit=fit,probe_fit=exact,**measure(fn,u,population,seen))
        experiments = []
        for t,y in tests:
            a,b,c = [predict(functions[key],u,t) for key in ("primary","rival","final")]
            experiments.append(dict(tape=t,observed=y,primary=a,rival=b,final=c,
                                    gap=sum(x!=w for x,w in zip(a,b,strict=True))))
        out[role] = dict(before=planned[u]["action"],after=decision[u],tests=experiments,
                         remaining=len(compatible(tests,choices)),
                         discriminates=all(stats[k]["fit"]==len(logs) for k in ("primary","rival"))
                         and any(x["gap"]>0 for x in experiments),**stats)
    return out


def summarize(data,r,key):
    a = "after" if key=="final" else "before"
    rows = [v[r][key] for v in data.values()]
    stable = [v[r] for v in data.values() if v["action"]=="keep"]
    return dict(actions=sum(v[r][a]==v["action"] for v in data.values()),
                false_alarm=sum(v[a]!="keep" for v in stable),
                changed_normal=sum(v[key]["short"]["correct"]<v[key]["short"]["n"] for v in stable),
                **{length:{k:sum(row[length][k] for row in rows)
                           for k in ("n","correct","positions","hits","unseen","unseen_correct")}
                   for length in ("short","long")})


def score():
    types,rows,seed = evidence()
    items = {role:methods(role) for role in ROLES}
    data = {}
    for u in UNITS:
        kind = types[u]
        pop = dict(short=[(t,read(t,kind)) for t in short()],
                   long=[(t,read(t,kind)) for t in long(seed)])
        data[u] = unit_score(u,kind,[(t,y) for x,t,y in rows if x==u],items,pop)
        print(u,kind,*[(r,data[u][r]["primary"]["short"]["correct"],
                          data[u][r]["final"]["short"]["correct"]) for r in ROLES],flush=True)
    return dict(units=data,summary={r:{key:summarize(data,r,key) for key in ("primary","final")}
                                    for r in ROLES})


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    archive,summary = ROOT/"archive.json",ROOT/"summary.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    result = score()
    if args.seal:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
