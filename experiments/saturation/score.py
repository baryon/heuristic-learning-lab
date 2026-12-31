"""Audit the interventions and compare programs on identical orders."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_trial import (ROOT,R,N,ROLES,ARMS,CAPS,ORDERS,check,valid,load,dump,digest,
                       inputs,labels,pack,answer,orders,read)


def records():
    labs,rand = inputs()
    stamp = load(R/"seeds.json")["time"]
    keys = labels()
    rows = {key:labs[i] for key,(_,i,_,_) in keys.items()}
    phases,answers = [],[]
    expected = set()
    for j in range(3):
        stage,t = pack(f"phase{j}",None,False)
        check(stamp<t and list(stage)==list(keys),j)
        stamp = t
        seen = {}
        for key,(r,i,c,arm) in keys.items():
            d = stage[key]
            check(d==seen.setdefault((r,rows[key]),d),"same information")
            check(d["status"]=="ok" and valid(d["test"],8),key)
            check(len(d["x"])==len(d["y"])==len(rows[key])+1,key)
            check(d["x"][:-1]==[a for _,a in rows[key]],"replay")
            check(d["proof"] is None or d["valid_proof"],"proof")
            expected.add(f"{j}-{key}")
        phases.append(stage)
        if j<2:
            ans,t = pack(f"answers{j}",answer(stage,rand,j),False)
            check(stamp<t,"feedback")
            stamp = t
            rows = {key:v+(tuple(ans[key]),) for key,v in rows.items()}
            answers.append(ans)
    tapes,stamp = orders(stamp,False)
    preds,t = pack("predictions",None,False)
    check(stamp<t and expected==set(preds),"predictions")
    check(all(valid(s,len(tapes)*12) for s in preds.values()),"scores")
    truth = {c:[read(t,c) for t in tapes] for c in CAPS}
    return phases,answers,preds,tapes,truth


def correct(s,ys):
    check(len(s)==len(ys)*12,"predicted length")
    return [s[i*12:i*12+12]==y for i,y in enumerate(ys)]


def pair(a,b):
    wins = sum(y and not x for x,y in zip(a,b,strict=True))
    losses = sum(x and not y for x,y in zip(a,b,strict=True))
    check(wins-losses==sum(b)-sum(a),"paired counts")
    return dict(wins=wins,losses=losses,net=wins-losses)


def focus(cap):
    offset = ORDERS+20*(int(cap)-3)
    return slice(offset,offset+20)


def report():
    phases,answers,preds,tapes,truth = records()
    stats = {}
    examples = {}
    prediction_types = {"".join(v):c for c,v in truth.items()}
    for r in ROLES:
        stats[r] = {}
        for c in CAPS:
            obs = "3" if c=="3" else "full"
            group = stats[r][c] = {}
            def label(i,arm):
                return f"{r}-{i}-{obs}-{arm}"
            def flags(i,arm,j):
                return correct(preds[f"{j}-{label(i,arm)}"],truth[c])
            def hits(arm,j):
                return [f for i in range(N) for f in flags(i,arm,j)[:ORDERS]]
            start = hits("self",0)
            rand = hits("random",2)
            for arm in ARMS:
                by_step = [hits(arm,j) for j in range(3)]
                check(start==by_step[0],"initial")
                distinguish = []
                perfect = []
                stress = {}
                for cap in (("3","4","5") if c=="full" else (c,)):
                    stress[cap] = [sum(sum(flags(i,arm,j)[focus(cap)]) for i in range(N))
                                   for j in range(3)]
                for i in range(N):
                    key = label(i,arm)
                    ts = [a[key][0] for a in answers]
                    target = "3" if c=="full" else c
                    first = next((j for j,t in enumerate(ts,1) if read(t,target)!=read(t,"full")),0)
                    distinguish.append(first)
                    corrects = [flags(i,arm,j) for j in range(3)]
                    # Require exact prediction on all 512 uniform and all 60 challenge orders.
                    perfect.append([all(v) for v in corrects])
                    if c in ("3","full"):
                        examples[key] = dict(tapes=ts,
                            suggested=[p[key]["test"] for p in phases[:2]],
                            models=[prediction_types.get(preds[f"{j}-{key}"],"other") for j in range(3)],
                            uniform=[sum(z[:ORDERS]) for z in corrects],
                            focus={cap:[sum(z[focus(cap)]) for z in corrects] for cap in CAPS[1:]})
                group[arm] = dict(uniform=list(map(sum,by_step)),n=N*ORDERS,
                    vs_initial=pair(start,by_step[-1]),vs_random=pair(rand,by_step[-1]),
                    first=distinguish.count(1),second=distinguish.count(2),never=distinguish.count(0),
                    perfect=[sum(v[j] for v in perfect) for j in range(3)],
                    immediate=sum(bool(j) and v[j] for j,v in zip(distinguish,perfect,strict=True)),
                    stress=stress)
    differences = {c:sum(a!=b for a,b in zip(truth["full"][:ORDERS],truth[c][:ORDERS],strict=True))
                   for c in CAPS[1:]}
    return dict(tries=load(R/"seeds.json")["tries"],differences=differences,scores=stats),examples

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
    print("batches attempted",result["tries"],"disagreements",result["differences"])
    for r in ROLES:
        for c in CAPS:
            for arm in ARMS:
                s = result["scores"][r][c][arm]
                print(r,c,arm,s["uniform"],"first",s["first"],"second",s["second"],
                      "net vs random",s["vs_random"]["net"],"directed",s["stress"])
