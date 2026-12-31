"""Validate decisions, referrals to the uniform family and outcome claims."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import (ROOT,R,ROLES,N,BUDGETS,GROUPS,KINDS,OLD,MAIN,FOCUS,check,load,
                    inputs,requests,pack,advance,observe,orders,digest,dump,tape,feedback,claims)
from explanations import audit
from stages import module


def replay():
    states,stamp = inputs()
    logs = {key:[] for key in states}
    seen = {}
    j = 0
    possible = {key:KINDS for key in states}
    while states:
        stage,stamp = pack(f"phase{j}",None,stamp)
        check(list(stage)==list(states),j)
        req = requests(states)
        for key,(r,k,rows,b) in states.items():
            d = stage[key]
            check(d==seen.setdefault(req[key],d),"same input")
            relevant = rows if not j else rows[-1:]
            live = tuple(s for s in possible[key] if all(observe(t,s)==y for t,y in relevant))
            possible[key] = live
            check(k in live,key)
            refuted = not any(s in OLD for s in live)
            fit = d["past"]==[v for _,v in rows]
            logs[key].append(dict(test=d["test"],reject=d["reject"],actual=refuted,
                                  certain=d["certain"],fit=fit,status=d["status"],left=len(live)))
        answers,states = advance(states,stage)
        _,stamp = pack(f"answers{j}",answers,stamp)
        for key,y in answers.items():
            logs[key][-1]["answer"] = y
        j += 1
    ts,stamp = orders(stamp)
    preds,_ = pack("predictions",None,stamp)
    check(set(preds)=={k for k,v in logs.items() if v[-1]["status"]=="ok"},"model keys")
    truth = {k:[observe(t,k) for t in ts] for k in KINDS}
    check(len({tuple(v[512:]) for v in truth.values()})==len(KINDS),"distinct settings")
    return logs,ts,truth,preds


def measure(k,log,pred,truth):
    d = log[-1]
    ok = tape(pred,612*12) and len(pred)==612*12
    a = [ok and pred[i*12:i*12+12]==y for i,y in enumerate(truth[k])]
    stats = dict(n=1,claims=len(log),cost=sum(len(s["test"]) for s in log),
                 error=int(not ok),fit=int(d["fit"]),refuted=int(d["actual"]),
                 reported=int(bool(d["reject"])),bad_reject=sum(v["reject"]!=v["actual"] for v in log),
                 fp=sum(v["reject"] is True and not v["actual"] for v in log),
                 fn=sum(v["reject"] is False and v["actual"] for v in log),
                 certain=int(bool(d["certain"])),unique=int(d["left"]==1),
                 unsupported=int(bool(d["certain"]) and d["left"]>1),
                 wrong_sure=int(bool(d["certain"]) and not all(a)),
                 wrong_replay_sure=int(bool(d["certain"]) and not d["fit"]),
                 perfect=int(all(a)),random=sum(a[:512]),directed=sum(a[512:]),focus=sum(a[-20:]))
    if k in MAIN:
        old = "55555" if k[0]=="5" else "00000"
        original = [x==y for x,y in zip(truth[old][-20:],truth[k][-20:],strict=True)]
        stats.update(base=sum(original),wins=sum(y and not x for x,y in zip(original,a[-20:],strict=True)),
                     losses=sum(x and not y for x,y in zip(original,a[-20:],strict=True)))
        check(stats["wins"]-stats["losses"]==stats["focus"]-stats["base"],k)
    return stats,next((i for i,x in enumerate(a) if not x),None)


def aggregate(rows):
    return {k:sum(d[k] for d in rows) for k in rows[0]}


def development(r):
    ns = module(R/r/"hypotheses.py")
    probes = {}
    for author in ROLES:
        probes[author] = [dict(**d,primary=ns["primary"](d["tape"]),rival=ns["rival"](d["tape"]))
                          for d in feedback(author)]
    return dict(author=claims(r),posthoc=audit(r),probes=probes)


def report():
    logs,ts,truth,preds = replay()
    cases = {}
    for key,log in logs.items():
        _,_,k,_ = key.split("-")
        p = preds.get(key,"")
        stats,j = measure(k,log,p,truth)
        example = None if j is None else dict(index=j,tape=ts[j],expected=truth[k][j],
                                              prediction=p[12*j:12*j+12])
        cases[key] = dict(rounds=log,stats=stats,miss=example)
    results = {}
    for r in ROLES:
        for b in BUDGETS:
            data = {}
            for name,ks in GROUPS.items():
                rows = [cases[f"{r}-{i}-{k}-{b}"]["stats"] for k in ks for i in range(N)]
                data[name] = aggregate(rows)
            results[f"{r}-{b}"] = data
    return dict(development={r:development(r) for r in ROLES},results=results),cases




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
    for key,v in result["results"].items():
        for group,d in v.items():
            print(key,group,"perfect",d["perfect"],"/",d["n"],"focus",d["focus"],"directed",
                  d["directed"],"cost",d["cost"],"unsupported",d["unsupported"],
                  "wrong_sure",d["wrong_sure"],"errors",d["error"],"review",d["bad_reject"])
