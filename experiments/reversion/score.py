"""Replay T6 from a verified T5 prefix. Only the runner knows the split time."""
import argparse
import csv
import hashlib
import random
import sys
from pathlib import Path
from statistics import mean, median

sys.path.insert(0,str(Path(__file__).resolve().parent))
from controller import Controller, VARIANTS, evidence, outputs
from run import ROOT, REC, SETTINGS, TAGS, LEVELS, check, digest, load, raw_file, seeds, world
from lab import dump


def parse(row, trace):
    probes={}
    for item in row["probes"].split():
        s,body=item.split(":")
        t=int(s)
        z=tuple(map(int,body[:4]))
        v=int(body[4:])
        check(1<=t<=96 and t not in probes and len(z)==4 and all(k in range(4) for k in z), "invalid probe")
        check(v==world.outlet(z,trace[t-1][3]),"incorrect bench answer")
        probes[t]=(z,v)
    check(len(probes)<=4 and (row["status"]!="ok" or
          list(probes)==list(map(int,row["requests"].split()))),"trial budget")
    check(set(row["moves"])<=set("0123") and len(row["moves"])<=96,"bad move")
    check(row["status"]!="ok" or len(row["moves"])==96,"short trace")
    confirmed=next((t for t,(z,v) in probes.items() if evidence(z,v)=="K"),None)
    return probes,confirmed


def play(row,trace,version,parsed):
    queries,confirmed=parsed
    policy=None
    branch=confirmed if version!="original" else None
    left=4
    moves,states,earned=[],[],[]
    recheck,changes=None,[]
    for t,(x,y,seen,state) in enumerate(trace,1):
        if branch and t==branch+1:
            policy=Controller(version,branch)
        if policy is None:
            mark="."
            cmd=queries[t][0] if t in queries else (
                int(row["moves"][t-1]) if len(row["moves"])>=t else -1)
        else:
            mark=policy.active
            cmd=policy.decide(x,t,left)
        states.append(mark)
        if isinstance(cmd,tuple):
            left-=1
            check(left>=0,"over budget")
            v=world.outlet(cmd,state)
            moves.append("Q")
            earned.append(0)
            if policy:
                check(recheck is None,"second recheck")
                recheck=t
                policy.observe(cmd,v,True)
        else:
            moves.append(str(cmd) if cmd in range(4) else "-")
            earned.append(int(cmd==y))
            if policy:
                policy.observe(x,y if seen else None,False)
        if policy and mark!=policy.active:
            changes.append(t)
    return dict(moves="".join(moves), states="".join(states), hits=earned,
                points=sum(earned), probes=4-left, recheck=recheck, changes=changes)


def group(tag,level,items):
    rows={}
    for kind in SETTINGS:
        with raw_file(tag,level,kind).open(newline="") as f:
            rows[kind]=list(csv.DictReader(f))
        check([int(r["index"]) for r in rows[kind]]==list(range(len(items))),"misaligned")
    for i,seed in enumerate(items):
        first,split,_=world.source(seed)
        cases={}
        for kind in SETTINGS:
            row=rows[kind][i]
            trace=list(world.inputs(seed,kind,level=="full"))
            parsed=parse(row,trace)
            versions={v:play(row,trace,v,parsed) for v in VARIANTS}
            cases[kind]=dict(trace=trace, confirmed=parsed[1], status=row["status"],
                             versions=versions)
        a,b=cases.values()
        cut=split-1
        check(a["trace"][:cut]==b["trace"][:cut],"different input prefixes")
        for v in VARIANTS:
            for key in ("moves","hits","states"):
                check(a["versions"][v][key][:cut]==b["versions"][v][key][:cut],"prefix disagreement")
        yield dict(index=i,first=first,split=split, cases=cases)


def rounded(seq):
    return round(mean(seq),7)


def metric(rows,kind,version):
    score=post=cost=used=wrong=0
    flags=early=switchback=after=after_queries=0
    delays=[]
    for item in rows:
        case=item["cases"][kind]
        run=case["versions"][version]
        split=item["split"]
        score+=run["points"]
        post+=sum(run["hits"][split-1:])
        cost+=run["probes"]
        used+=int(run["recheck"] is not None)
        after_queries+=int((run["recheck"] or 0)>=split)
        changes=run["changes"]
        flags+=bool(changes)
        switchback+=len(changes)>=2
        early+=bool(changes and (kind=="known" or changes[0]<split))
        if kind=="return" and case["confirmed"]:
            if run["states"][split-1]=="F":
                delays.append(0)
            elif t:=next((t for t in changes[::2] if t>=split),None):
                delays.append(t-split+1)
        for t,(mark,move,(x,y,seen,state)) in enumerate(zip(run["states"],run["moves"],case["trace"],strict=True),1):
            if mark=="." or move=="Q":
                continue
            if int(move)!=world.outlet(x,state):
                wrong+=1
                after+=int(t>=split)
    return dict(points=score,mean=round(score/len(rows),7),after_points=post,
                probes=cost,rechecks=used,checks_after_split=after_queries,
                any_revert=flags,wrong_first_revert=early,reapply=switchback,
                incorrect_standard=wrong,incorrect_after_split=after,
                reached_F_after_recovery=len(delays),median_wait=median(delays) if delays else None)


def compare(rows,base,alternative):
    out={}
    paired=[]
    for kind in SETTINGS:
        borrowed=gain=loss=before=after=0
        delta=[]
        for row in rows:
            v=row["cases"][kind]["versions"]
            a,b=v[base],v[alternative]
            changes=[new-old for new,old in zip(b["hits"],a["hits"],strict=True)]
            cut=row["split"]-1
            before+=sum(changes[:cut])
            after+=sum(changes[cut:])
            if b["recheck"] and not a["recheck"]:
                j=b["recheck"]-1
                borrowed+=a["hits"][j]
                changes[j]=0
            gain+=changes.count(1)
            loss+=changes.count(-1)
            delta.append(b["points"]-a["points"])
        check(sum(delta)==before+after==gain-loss-borrowed,"unbalanced scores")
        out[kind]=dict(delta=rounded(delta),net=sum(delta),before=before,after=after,
                       dropped=borrowed, gain=gain, loss=loss)
        paired.append(delta)
    joint=[(x+y)/2 for x,y in zip(*paired,strict=True)]
    rng=random.Random(6106)
    draws=sorted(sum(rng.choices(joint,k=len(joint)))/len(joint) for _ in range(10000))
    x,y=map(sum,paired)
    out.update(delta=rounded(joint),ci95=[round(draws[i],7) for i in (249,9749)],
               break_even=round(-y/(x-y),7) if x!=y and min(x,y)<=0<=max(x,y) else None)
    return out


def summary(tag,level,items):
    rows=list(group(tag,level,items))
    result={}
    checksum=hashlib.sha256()
    for kind in SETTINGS:
        cases=[r["cases"][kind] for r in rows]
        counts=dict(errors=sum(c["status"]!="ok" for c in cases),
                    confirmed=sum(c["confirmed"] is not None for c in cases),
                    before_split=sum(0<(c["confirmed"] or 0)<r["split"] for r,c in zip(rows,cases)))
        result[kind]=dict(counts=counts,policies={v:metric(rows,kind,v) for v in VARIANTS})
        for c in cases:
            for v in VARIANTS:
                run=c["versions"][v]
                checksum.update((run["states"]+run["moves"]).encode()+bytes(run["hits"]))
    result["traces"]=checksum.hexdigest()
    result["comparisons"]={f"{b}-{a}":compare(rows,a,b) for a,b in [
        ("two","two_check"),("one","one_check"),("two","one"),
        ("two_check","one_check"),("original","two_check"),("lock","two")]}
    return result


def report():
    items=seeds()
    result={}
    for tag in TAGS:
        for level in LEVELS:
            name=tag+"_"+level
            r=result[name]=summary(tag,level,items)
            print(name, r["return"]["counts"], r["comparisons"]["two_check-two"],flush=True)
    return result


def archive():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args=cli.parse_args()
    path=ROOT/"summary.json"
    lock=ROOT/"archive.json"
    if not args.seal:
        check(load(lock)==archive(),"archive mismatch")
    table=report()
    if args.seal:
        dump(path,table)
        dump(lock,archive())
    check(load(path)==table,"summary mismatch")
