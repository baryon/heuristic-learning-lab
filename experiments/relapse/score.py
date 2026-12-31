"""T7 score audit, timing checks and paired bootstrap."""
import argparse
import csv
import random
import sys
from pathlib import Path
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parent))
from campaign import (ROOT, REC, KINDS, TAGS, ROLES, check, digest, dump, inputs,
                      limits, load, samples, world)


def decode(row,seed,kind):
    stream=list(inputs(seed,kind))
    requests=list(map(int,row["requests"].split()))
    probes={}
    for s in row["probes"].split():
        moment,body=s.split(":")
        t=int(moment)
        check(1<=t<=96 and t not in probes and len(body)==5 and set(body)<=set("0123"),"probe")
        z=tuple(map(int,body[:4]))
        check(int(body[4])==world.outlet(z,stream[t-1][3]),"answer")
        probes[t]=body
    alarms=list(map(int,row["alarms"].split()))
    moves=row["moves"]
    check(len(probes)<=4 and len(moves)<=96 and set(moves)<=set("0123"), "action budget")
    check(not alarms or (min(alarms)>=1 and max(alarms)<=96 and alarms==sorted(set(alarms))),"alarm")
    failed=row["status"]!="ok"
    if not failed:
        check(len(moves)==96 and list(probes)==requests,"incomplete response")
    mask="".join("Q" if i in probes else v for i,v in enumerate(moves.ljust(96,"-"),1))
    points=[int(a==str(y)) for a,(_,y,_,_) in zip(mask,stream,strict=True)]
    clean=[int(a==str(world.outlet(x,state))) for a,(x,_,_,state) in zip(mask,stream,strict=True)]
    alert=alarms[0] if alarms else 0
    begin,mid,last=limits(seed)
    if kind=="stable":
        outcome="false" if alert else "quiet"
    elif not alert:
        outcome="miss"
    elif alert<begin:
        outcome="early"
    elif stream[alert-1][3]=="base":
        outcome="normal_again"
    else:
        outcome="detected"
    return dict(steps=points,clean=sum(clean),moves=mask,alarms=alarms,probes=probes,
                alert=outcome,failed=failed,split=(begin,mid,last))


def common_prefix(a,b,split):
    n=split-1
    for key in ("moves","steps"):
        check(a[key][:n]==b[key][:n],"different histories")
    for key in ("probes","alarms"):
        def events(run):
            events=run[key]
            return [(k,events[k]) if isinstance(events,dict) else k for k in events if k<=n]
        check(events(a)==events(b),"different prefix evidence")


def read_tag(tag,seeds):
    data={}
    for kind in KINDS:
        with (REC/f"{tag}-{kind}.csv").open(newline="") as f:
            records=list(csv.DictReader(f))
        check([int(r["i"]) for r in records]==list(range(len(seeds))),"pairing")
        data[kind]=[decode(r,s,kind) for r,s in zip(records,seeds,strict=True)]
    for i,s in enumerate(seeds):
        begin,mid,last=limits(s)
        for kind in KINDS:
            common_prefix(data["stable"][i],data[kind][i],begin)
        for kind in KINDS[2:]:
            common_prefix(data["persist"][i],data[kind][i],mid)
        common_prefix(data["recover"][i],data["relapse"][i],last)
    return data


def paired(values):
    rng=random.Random(7107)
    n=len(values)
    draws=sorted(sum(rng.choices(values,k=n))/n for _ in range(10000))
    return dict(mean=round(mean(values),6), ci95=[round(draws[i],6) for i in (249,9749)])


def metrics(traces):
    return dict(score=sum(sum(t["steps"]) for t in traces),
                clean=sum(t["clean"] for t in traces),
                queries=sum(len(t["probes"]) for t in traces),
                errors=sum(t["failed"] for t in traces),
                alerts={x:sum(t["alert"]==x for t in traces)
                        for x in ("false","quiet","early","detected","miss","normal_again")})


def compare(old,new,kind):
    changes=[]
    gains=losses=0
    phases=[0,0,0,0]
    calls=[0,0,0,0]
    for a,b in zip(old,new,strict=True):
        check(a["split"]==b["split"],"not paired")
        delta=[y-x for x,y in zip(a["steps"],b["steps"],strict=True)]
        changes.append(sum(delta))
        gains+=delta.count(1)
        losses+=delta.count(-1)
        cut=[0]+[t-1 for t in a["split"]]+[96]
        for j in range(4):
            phases[j]+=sum(delta[cut[j]:cut[j+1]])
            calls[j]+=sum(int(y=="Q")-int(x=="Q") for x,y in
                          zip(a["moves"][cut[j]:cut[j+1]],b["moves"][cut[j]:cut[j+1]],strict=True))
    check(sum(phases)==sum(changes)==gains-losses,"not balanced")
    before=metrics(old)
    after=metrics(new)
    check(after["score"]-before["score"]==sum(changes),"score mismatch")
    check(sum(calls)==after["queries"]-before["queries"],"query mismatch")
    result=dict(original=before,revision=after,gains=gains,losses=losses,
                better=sum(v>0 for v in changes),same=changes.count(0),worse=sum(v<0 for v in changes),
                net=sum(changes),phases=phases,query_deltas=calls)
    if kind=="replace":
        result["after_switch"]=sum(phases[2:])
    if kind=="relapse":
        result.update(after_switch=phases[3],recovery=phases[2])
    return result,changes


def first_spell(rows):
    # Use the common first fault once per seed. An early or absent alarm
    # earns no detection credit and is charged the full length of the spell.
    hits=0
    wait=0
    for r in rows:
        start,end,_=r["split"]
        t=r["alarms"][0] if r["alarms"] else 0
        if start<=t<end:
            hits+=1
            wait+=t-start
        else:
            wait+=end-start
    return dict(hits=hits,wait_steps=wait)


def late(old,new,cut):
    # A query always earns zero. Count failed production separately.
    diffs=[]
    queries=misses=0
    for a,b in zip(old,new,strict=True):
        i=a["split"][cut]-1
        delta=sum(b["steps"][i:])-sum(a["steps"][i:])
        diffs.append(delta)
        queries+=b["moves"][i:].count("Q")-a["moves"][i:].count("Q")
        def wrong(r):
            return sum(m!="Q" and not v for m,v in zip(r["moves"][i:],r["steps"][i:],strict=True))
        misses+=wrong(b)-wrong(a)
    check(-queries-misses==sum(diffs),"unbalanced losses")
    return dict(extra_queries=queries,extra_unsuccessful=misses,net=sum(diffs),**paired(diffs))


def diagnostics(old,new):
    return dict(first_original=first_spell(old["persist"]),
                first_revision=first_spell(new["persist"]),
                after_recovery=late(old["recover"],new["recover"],1),
                after_relapse=late(old["relapse"],new["relapse"],2),
                after_replacement=late(old["replace"],new["replace"],1))


def summarize():
    seeds=samples()
    results={}
    for role in ROLES:
        old=read_tag(role+"0",seeds)
        new=read_tag(role+"1",seeds)
        values=[]
        info={}
        for k in KINDS:
            info[k],diffs=compare(old[k],new[k],k)
            values.append(diffs)
        overall=paired([mean(v) for v in zip(*values,strict=True)])
        overall.update(original=metrics([r for seq in old.values() for r in seq]),
                       revision=metrics([r for seq in new.values() for r in seq]))
        results[role]=dict(conditions=info,overall=overall,posthoc=diagnostics(old,new))
    return results


def files():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    opts=cli.parse_args()
    archive=ROOT/"archive.json"
    path=ROOT/"summary.json"
    if not opts.seal:
        check(load(archive)==files(),"archive differs")
    report=summarize()
    if opts.seal:
        dump(path,report)
        dump(archive,files())
    check(load(path)==report,"summary changed")
    for tag,r in report.items():
        print(tag,r["overall"])
