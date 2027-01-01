"""Score ten counterfactuals per seed, bootstrapping only whole blocks."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from repair import (ROOT,PRIOR,ROLES,ARMS,GROUPS,WINDOW,BUDGET,N,check,load,dump,digest,
                    cases,records,seeds,read,targeted)

spec = spec_from_file_location("handoff_score",PRIOR/"score.py")
handoff = module_from_spec(spec)
spec.loader.exec_module(handoff)
monitor = handoff.monitor


def audit(paths):
    calendar = paths["plan"]["checks"]
    check(len(calendar)==BUDGET,"count")
    for arm,p in paths.items():
        check(not p["error"] and list(calendar)==list(p["checks"]),"calendar")
        debt = cleared = ""
        for k,(plan,_) in calendar.items():
            day = int(k)
            prev = p["states"][day-2] if day>1 else "-"
            q,y = p["checks"][k]
            expected = plan
            if arm!="plan" and prev!="-":
                expected = targeted(prev)
                debt = ""
                if arm in ("once","roll") and plan!=expected and y==read(expected,"") and p["states"][day-1]=="-":
                    debt,cleared = plan,prev
            elif debt:
                expected = debt
                debt = plan if arm=="roll" and plan[0] not in (cleared,debt[0]) else ""
            if p["states"][day-1]!="-":
                debt = ""
            check(expected==q==targeted(q[0]),"appointment")


def bounds(events):
    if len(events)==1:
        return events[0][1],"-"
    return events[1][0],events[1][2]


def metrics(row,orders,events,arm):
    overall,_ = monitor.grade(row,orders,events,arm)
    start,x = bounds(events)
    w = row["states"][start-1:start-1+WINDOW]
    check(len(w)==WINDOW,"length")
    gap = row["states"][events[0][1]-1:start-1]
    return dict(n=1,days=w.count(x),reached=int(x in w),full=overall["correct"],
                gap=gap.count("-"),carried=int(x!="-" and row["states"][start-2]==x),
                probes=overall["probes"],miss=overall["miss"])


def compare(paths,events,arm):
    start,x = bounds(events)
    window = {a:p["states"][start-1:start-1+WINDOW] for a,p in paths.items()}
    f,t = window["focus"],window[arm]
    out = dict(wins=sum(b==x and a!=x for a,b in zip(f,t,strict=True)),
               losses=sum(a==x and b!=x for a,b in zip(f,t,strict=True)))
    if x=="-":
        return out
    saved = x in t and x not in f
    lost = x in f and x not in t
    both = x in t and x in f
    out.update(saved=int(saved),plan_saved=int(saved and x in window["plan"]),lost=int(lost),
               earlier=int(both and t.index(x)<f.index(x)),later=int(both and t.index(x)>f.index(x)),
               same=int(both and f.index(x)==t.index(x)),neither=int(x not in t and x not in f))
    if saved or lost:
        good,bad = (arm,"focus") if saved else ("focus",arm)
        day = start+window[good].index(x)
        k = str(day)
        # A changed diagnosis must be supported by a different observed tape.
        q,y = paths[good]["checks"][k]
        z,w = paths[bad]["checks"][k]
        check(y==read(q,x)!=read(q,"") and w==read(z,x)==read(z,""),"evidence")
    return out


def block(seed,rows):
    orders,scenarios = cases(seed)
    check(len(rows)==len(scenarios)*len(ROLES)*len(ARMS),"size")
    out = {}
    for r in ROLES:
        for group in GROUPS:
            results = []
            for name,ev in scenarios.items():
                if not name.startswith(group):
                    continue
                paths = {a:rows[f"{r}-{name}-{a}"] for a in ARMS}
                audit(paths)
                start,_ = bounds(ev)
                for a,d in paths.items():
                    check(handoff.prefix(d,start)==handoff.prefix(rows[f"{r}-clear-{a}"],start),"prefix")
                row = {a:metrics(d,orders,ev,a) for a,d in paths.items()}
                for a in ("once","roll"):
                    row[a+"_pair"] = compare(paths,ev,a)
                results.append(row)
            check(len(results)==(4 if group in ("direct","later") else 1),"balance")
            out[r,group] = {k:monitor.total([v[k] for v in results]) for k in results[0]}
    return out


def summarize(blocks,r,g):
    rows = [b[r,g] for b in blocks]
    out = {k:monitor.total([v[k] for v in rows]) for k in rows[0]}
    for a in ("once","roll"):
        p = out[a+"_pair"]
        check(p["wins"]-p["losses"]==out[a]["days"]-out["focus"]["days"],"days")
        if g!="clear":
            check(p["saved"]-p["lost"]==out[a]["reached"]-out["focus"]["reached"],"detection")
            check(sum(p[k] for k in ("saved","lost","earlier","later","same","neither"))==out[a]["n"],"partition")
        deltas = [(v[a]["days"]-v["focus"]["days"])/v[a]["n"] for v in rows]
        p["interval"] = monitor.interval(deltas,2601)
    return out


def report():
    blocks = [block(s,v) for s,v in zip(seeds(),records(),strict=True)]
    check(len(blocks)==N,"blocks")
    return {r:{g:summarize(blocks,r,g) for g in GROUPS} for r in ROLES}


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    archive,summary = ROOT/"archive.json",ROOT/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(archive)==manifest(),"archive")
    result = report()
    if create:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
    for r,data in result.items():
        for g,d in data.items():
            print(r,g,*(a+" "+str(d[a+"_pair"]["interval"]["mean"]) for a in ("once","roll")))
