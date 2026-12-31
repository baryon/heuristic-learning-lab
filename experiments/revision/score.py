"""Verify T18 chronology and measure matched predictions on each setting."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import (R,ROOT,ROLES,ORDERS,SIZE,KINDS,CONTROLS,EXTRA,trial,check,dump,load,
                    inputs,read,digest,path,result,valid,claims,feedback)


def records():
    cases,orders = inputs()
    stamp = load(R/"seeds.json")["time"]

    def unpack(name):
        nonlocal stamp
        lock = load(R/(name+".lock.json"))
        check(stamp<lock["time"] and lock["hash"]==digest(path(name)),name)
        stamp = lock["time"]
        return result(name)

    models = {}
    expected = set()
    for j in range(3):
        stage = unpack(f"phase{j}")
        keys = trial.keys(cases)
        check(keys==list(stage),j)
        replies = unpack(f"answers{j}") if j<2 else None
        if replies is not None:
            check(keys==list(replies),j)
        for ((i,k,code),rows),label in zip(cases.items(),keys,strict=True):
            d = stage[label]
            idx = f"{j}-{label}"
            check(valid(d["test"],8),idx)
            if replies is not None:
                check(replies[label]==read(d["test"],k),idx)
            if d["status"]=="ok":
                expected.add(idx)
                check(len(d["x"])==len(d["y"])==len(rows)+1,idx)
                check(all(valid(t,8) for t in d["x"]+d["y"]),idx)
            models[idx] = dict(proof=int(d["valid_proof"]),
                               invalid=int(d["proof"] is not None and not d["valid_proof"]),
                               fit=int(d["x"][:-1]==[a for t,a in rows]))
        if replies is not None:
            cases = trial.advance(cases,stage,replies)
    data = unpack("predictions")
    check(set(data)==expected,"prediction keys")
    for idx,m in models.items():
        seq = data.get(idx,"")
        ok = valid(seq,ORDERS*12)
        m.update(error=int(not ok),slots=seq if ok else "?"*(ORDERS*12))
    truth = {k:"".join(read(t,k) for t in orders[k]) for k in KINDS}
    return models,orders,truth


def pair(old,new,truth):
    check(len(old)==len(new)==len(truth) and len(truth)%12==0,"paired orders")
    w = l = a = b = changed = 0
    for p in range(0,len(truth),12):
        x,y,z = (s[p:p+12] for s in (old,new,truth))
        a += x==z
        b += y==z
        w += y==z and x!=z
        l += x==z and y!=z
        changed += x!=y
    check(b-a==w-l,"accounting")
    return dict(n=len(truth)//12,old=a,new=b,wins=w,losses=l,changed=changed)


def summarize(models,truth):
    groups = {**{k:(k,) for k in KINDS},"controls":CONTROLS,"extra":EXTRA}
    def single(idx,k):
        a,b = (models[idx+v] for v in "01")
        out = pair(a["slots"],b["slots"],truth[k])
        for label,m in (("old",a),("new",b)):
            for field in ("fit","proof","invalid","error"):
                out[label+"_"+field] = m[field]
        return out

    def total(rows):
        return {key:sum(row[key] for row in rows) for key in rows[0]}

    stats = {}
    for r in ROLES:
        metrics = {k:[[single(f"{j}-{i}-{k}-{r}",k) for i in range(SIZE)] for j in range(3)] for k in KINDS}
        stats[r] = {name:[total([d for k in ks for d in metrics[k][j]]) for j in range(3)]
                    for name,ks in groups.items()}
    return stats


def development(r):
    d = claims(r)
    actual = feedback(r)
    return dict(fit=[d[name]["fit"] for name in ("primary","rival")],
                probes=[dict(**item,primary=d["primary"]["tests"][i],rival=d["rival"]["tests"][i])
                        for i,item in enumerate(actual)])


def report():
    models,orders,truth = records()
    return dict(development={r:development(r) for r in ROLES},scores=summarize(models,truth))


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
    data = report()
    if args.seal:
        dump(summary,data)
        dump(archive,manifest())
    check(load(summary)==data,"summary")
    for r,stats in data["scores"].items():
        for k in ("N2","controls",*EXTRA):
            print(r,k,[(v["old"],v["new"],v["wins"],v["losses"]) for v in stats[k]])
        for key in ("old_error","new_error","old_invalid","new_invalid"):
            print(r,key,sum(v[key] for k in KINDS for v in stats[k]))
