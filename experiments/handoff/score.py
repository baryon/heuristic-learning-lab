"""Score exactly 36 post-switch days at every tested gap."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shift import (R,ROOT,PREV,ROLES,N,WINDOW,GAPS,ARMS,DAYS,check,digest,load,dump,
                   cases,records,seeds,read,truth,targeted)

spec = spec_from_file_location("patrol_score",PREV/"score.py")
monitor = module_from_spec(spec)
spec.loader.exec_module(monitor)


def window(row,events,orders,arm):
    overall,_ = monitor.grade(row,orders,events,arm)
    (_,end,old),(start,_,new) = events
    states = row["states"]
    w = states[start-1:start-1+WINDOW]
    check(len(w)==WINDOW,"window length")
    return dict(n=1,days=w.count(new),held=w.count(old),normal=w.count("-"),
                other=WINDOW-w.count(new)-w.count(old)-w.count("-"),
                detected=int(new in w),wait=w.find(new) if new in w else 0,
                probes=sum(start<=int(d)<start+WINDOW for d in row["checks"]),
                all_probes=overall["probes"],full=overall["correct"],
                gap_days=states[end-1:start-1].count("-"),miss=overall["miss"])


def prefix(row,day):
    return (row["states"][:day-1],{d:v for d,v in row["checks"].items() if int(d)<day},
            [d for d in row["miss"] if d<day])


def paired(paths,events):
    (_,end,old),(start,_,new) = events
    p,f = paths["plan"],paths["focus"]
    check(list(p["checks"])==list(f["checks"]),"calendar")
    for d,(q,y) in p["checks"].items():
        prev = f["states"][int(d)-2] if int(d)>1 else "-"
        replaced = targeted(prev) if prev!="-" else q
        check(f["checks"][d][0]==replaced,"target")
    stop = start+WINDOW
    held = p["states"][end-2]==old
    check(held==(f["states"][end-2]==old),"common first state")
    w = p["states"][start-1:stop-1]
    z = f["states"][start-1:stop-1]
    skipped = []
    for day in range(start,stop):
        k = str(day)
        if k not in p["checks"]:
            continue
        a,y = p["checks"][k]
        b,v = f["checks"][k]
        if (read(a,"")!=read(a,new) and read(b,"")==read(b,new)
                and f["states"][day-2]==old and w[day-start]==new and z[day-start]!=new):
            check(y==read(a,new) and v==read(b,new) and b==targeted(old),"counterfactual")
            skipped.append(day)
    return dict(prev=int(held),wins=sum(b==new and a!=new for a,b in zip(w,z,strict=True)),
                losses=sum(a==new and b!=new for a,b in zip(w,z,strict=True)),
                conditional=(z.count(new)-w.count(new)) if held else 0,
                lost=int(new in w and new not in z),gained=int(new in z and new not in w),
                replaced=len(skipped),flows=int(bool(skipped))),skipped


def summarize(blocks,r):
    out = {}
    differences = {}
    for g in GAPS:
        data = [v[r,g] for v in blocks]
        totals = {arm:monitor.total([d[arm] for d in data]) for arm in (*ARMS,"pair")}
        diffs = {a:[d[a]["days"]-d["plan"]["days"] for d in data] for a in ("focus","auto")}
        differences[g] = diffs
        if g in (0,20):
            totals["intervals"] = {a:monitor.interval(d,2501) for a,d in diffs.items()}
        check(sum(diffs["focus"])==totals["pair"]["wins"]-totals["pair"]["losses"],g)
        out[str(g)] = totals
    return dict(gaps=out,shift=monitor.interval([a-b for a,b in
                zip(differences[20]["focus"],differences[0]["focus"],strict=True)],2501))


def report():
    blocks = []
    for seed,block in zip(seeds(),records(),strict=True):
        orders,conditions = cases(seed)
        row = {}
        for r in ROLES:
            for g,events in conditions.items():
                paths = {a:block[f"{r}-{g}-{a}"] for a in ARMS}
                for a,d in paths.items():
                    end = events[0][1]
                    check(prefix(d,end)==prefix(block[f"{r}-0-{a}"],end),"no anticipation")
                info = {a:window(d,events,orders,a) for a,d in paths.items()}
                info["pair"],_ = paired(paths,events)
                row[r,g] = info
        blocks.append(row)
    return {r:summarize(blocks,r) for r in ROLES},blocks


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
    result,_ = report()
    if create:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
    for r,data in result.items():
        print(r,"direct",data["gaps"]["0"]["intervals"],"20 minus 0",data["shift"])
