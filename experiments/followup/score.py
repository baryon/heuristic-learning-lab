"""Audit the counterfactual schedules, preserve pairing, and localize changed days."""
import argparse
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intervene import (HERE as ROOT,PREV,ROLES,KINDS,DAYS,ARMS,digest,load,dump,check,
                       inputs,streams,archive,truth,read,targeted,verify_old)

spec = spec_from_file_location("patrol_score",PREV/"score.py")
previous = module_from_spec(spec)
spec.loader.exec_module(previous)
CONTRASTS = (("plan","periodic"),("focus","plan"),("auto","focus"),("auto","periodic"))


def audit(paths,events,orders):
    # No group can have a different inspection prior to the first evidence
    # from the probes. An informative normal job can precede today's choice.
    plan,focus,auto = [paths[k] for k in ("plan","focus","auto")]
    days = list(plan["checks"])
    check(days==list(focus["checks"]),"same days")
    altered = 0
    for d in days:
        x = focus["states"][int(d)-2] if int(d)>1 else "-"
        expected = targeted(x) if x!="-" else plan["checks"][d][0]
        check(expected==focus["checks"][d][0],"target")
        altered += expected!=plan["checks"][d][0]
    for d,t in enumerate(orders,1):
        if read(t,truth(events,d))!=read(t,""):
            break
        vals = [v["checks"].get(str(d)) for v in (plan,focus,auto)]
        check(vals[0]==vals[1]==vals[2],"before evidence")
        if vals[0] and read(vals[0][0],"")!=vals[0][1]:
            break
    return altered


def difference(a,b,labels,ea,eb):
    out = dict(wins_normal=0,losses_normal=0,wins_changed=0,losses_changed=0)
    for x,y,t in zip(a["states"],b["states"],labels,strict=True):
        if (x==t)!=(y==t):
            out[("wins" if x==t else "losses")+("_normal" if t=="-" else "_changed")] += 1
    out.update(first_changed=int(bool(ea) and ea[0]["hit"]!=eb[0]["hit"]),
               recurrence=int(len(ea)>1 and ea[1]["hit"] is not None)-int(len(eb)>1 and eb[1]["hit"] is not None),
               cost_delta=len(a["checks"])-len(b["checks"]))
    return out


def compute(group,source):
    rows = archive(group)
    if group=="prior":
        verify_old(rows)
    blocks = []
    for seed,row in zip(source,rows,strict=True):
        orders,scenarios = streams(seed)
        block = {}
        for kind,events in scenarios.items():
            labels = "".join(truth(events,d) or "-" for d in range(1,DAYS+1))
            for r in ROLES:
                paths = {a:row[f"{kind}-{r}-{a}"] for a in ARMS}
                changed = audit(paths,events,orders)
                stats,episodes = {},{}
                for a,path in paths.items():
                    stats[a],episodes[a] = previous.grade(path,orders,events,a)
                    check(not stats[a]["errors"],a)
                deltas = {}
                for a,b in CONTRASTS:
                    d = difference(paths[a],paths[b],labels,episodes[a],episodes[b])
                    d["delta"] = stats[a]["correct"]-stats[b]["correct"]
                    check(d["delta"]==d["wins_normal"]+d["wins_changed"]
                          -d["losses_normal"]-d["losses_changed"],"accounting")
                    deltas[a+"-"+b] = d
                block[kind,r] = (stats,deltas,changed)
        blocks.append(block)
    data = {}
    for r in ROLES:
        out = {}
        for label in (*KINDS,"all"):
            kinds = KINDS if label=="all" else (label,)
            sel = [v[k,r] for v in blocks for k in kinds]
            stats = {a:previous.total([g[a] for g,d,n in sel]) for a in ARMS}
            pairs = {}
            for a,b in CONTRASTS:
                key = a+"-"+b
                totals = previous.total([d[key] for g,d,n in sel])
                if label=="all":
                    diffs = [sum(v[k,r][1][key]["delta"] for k in KINDS)/len(KINDS) for v in blocks]
                    totals.update(previous.interval(diffs,2401))
                pairs[key] = totals
            out[label] = dict(groups=stats,pairs=pairs,altered=sum(n for g,d,n in sel))
        data[r] = out
    return data


def report():
    return {name:compute(name,seeds) for name,seeds in inputs().items()},None


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    manifest_path,summary = ROOT/"archive.json",ROOT/"summary.json"
    create = cli.parse_args().seal
    if not create:
        check(load(manifest_path)==manifest(),"manifest_path")
    result,_ = report()
    if create:
        dump(summary,result)
        dump(manifest_path,manifest())
    check(load(summary)==result,"summary")
    for r,g in result["fresh"].items():
        print(r,[(k,round(v["mean"],3),round(v["lo"],3),round(v["hi"],3))
                 for k,v in g["all"]["pairs"].items()])
