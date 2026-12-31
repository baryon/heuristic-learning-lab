"""Reconstruct every T17 decision and calculate paired counts."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import stages
from trial import REC,HERE,ALL,OLD,NEW,ORDERS,REPS,ROLES,test_orders,keys,valid,read,check,load,digest,legacy
from capture import dump


def assess(idx,rows,d,ref,preds,truth,answer):
    old = ref["prior"][idx]
    ok = d["status"]=="ok"
    if ok:
        check(len(d["x"])==len(d["y"])==len(rows)+1,idx)
        check(all(valid(t,8) for t in d["x"]+d["y"]),"invalid forecast")
    p = preds.get(idx,"")
    valid_prediction = ok and valid(p,12*ORDERS)
    correct = 0
    wrong = None
    if valid_prediction:
        for j,y in enumerate(truth):
            if y==p[12*j:12*j+12]:
                correct += 1
            elif wrong is None:
                wrong = j
    active = answer is not None
    def fit(name):
        return ok and all(row[1]==v for row,v in zip(rows,d[name][:-1],strict=True))
    a,b = fit("x"),fit("y")
    dis = active and a and b and d["x"][-1]!=d["y"][-1]
    win = active and ok and d["x"][-1]==answer
    alt = active and ok and d["y"][-1]==answer
    return dict(n=1,correct=correct,error=int(not valid_prediction),first_error=wrong,
                ruled_out=int(old["remaining"]==0),claimed=int(d["proof"] is not None),
                proof=int(old["valid_proof"]),invalid=int(d["proof"] is not None and not old["valid_proof"]),
                fits=int(a),fits_rival=int(b),test=int(active),distinct=int(dis),
                main_hit=int(win),rival_hit=int(alt),only_main=int(dis and win),
                only_rival=int(dis and alt),neither=int(dis and not (win or alt)),
                perfect=int(correct==ORDERS),success=int(old["valid_proof"] and a and correct==ORDERS),
                fitted=old.get("correct",0))


def aggregate(values):
    out = {key:sum(v[key] for v in values) for key in values[0] if key!="first_error"}
    out["rate"] = 100*out["correct"]/(ORDERS*out["n"])
    return out


def report():
    snapshots = stages()
    ref = load(REC/"reference.json")
    preds = load(REC/"predictions.json")
    orders = test_orders()
    actual = {k:[read(t,k) for t in orders[k]] for k in ALL}
    for k,obj in ref["oracle"].items():
        check(sum(legacy.read(obj["index"],t)==y for t,y in zip(orders[k],actual[k]))==obj["correct"],k)
    info = {}
    for j,(cases,models) in enumerate(snapshots):
        feedback = load(REC/f"answers{j}.json") if j<2 else {}
        for (i,k,r),label in zip(cases,keys(cases),strict=True):
            idx = f"{j}-{label}"
            rows = cases[(i,k,r)]
            info[idx] = assess(idx,rows,models[label],ref,preds,actual[k],feedback.get(label))
    stats = {}
    groups = {"new":NEW,"old":OLD,**{k:(k,) for k in ALL}}
    for r in ROLES:
        stats[r] = {}
        for name,group in groups.items():
            entries = [[info[f"{j}-{i}-{k}-{r}"] for k in group for i in range(REPS)] for j in range(3)]
            a,c = entries[0],entries[2]
            delta = [y["correct"]-x["correct"] for x,y in zip(a,c,strict=True)]
            stats[r][name] = dict(rounds=[aggregate(v) for v in entries],
                                  oracle=sum(ref["oracle"][k]["correct"] for k in group)*REPS,
                                  wins=sum(x>0 for x in delta),ties=delta.count(0),losses=sum(x<0 for x in delta))
    return stats,info


def manifest():
    return {str(p.relative_to(HERE)):digest(p) for p in sorted(HERE.rglob("*"))
            if p.is_file() and p.name!="archive.json" and "__pycache__" not in p.parts}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seal",action="store_true")
    args = cli.parse_args()
    archive,summary = HERE/"archive.json",HERE/"summary.json"
    if not args.seal:
        check(load(archive)==manifest(),"archive")
    result,_ = report()
    if args.seal:
        dump(summary,result)
        dump(archive,manifest())
    check(load(summary)==result,"summary")
    for r,v in result.items():
        for name in ("new","old"):
            print(r,name,[round(x["rate"],3) for x in v[name]["rounds"]],
                  "errors",sum(x["error"] for x in v[name]["rounds"]))
