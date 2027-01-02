"""Locked paired outcomes. Random expectations average positions within devices first."""
from pathlib import Path
import sys
from operator import itemgetter
from statistics import mean,median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials43 import *


def grade(d,m,r):
    if r is None:
        return t42.grade(d,m,None,dict(proposals=[]))
    acts = [a for a,w in r["actions"]]
    records = [[t42.digits(a[1]),t42.digits(a[2]),*a[9:]] for a in acts]
    s = t42.grade(d,m,dict(decisions=records),dict(proposals=[[a[0],a[3]] for a in acts]))
    start = d["start"]
    seq = acts[start:start+16]
    truth = W.truth(d,m,start)
    s.update(proofs=sum(a[9]=="validated" for a in seq),
             bad_proofs=sum(a[9]=="validated" and a[1]!=truth for a in seq),
             revoked=sum(a[9]=="revoke" for a in seq),
             revisions=sum(a[1]!=b[1] for a,b in zip(seq,acts[start-1:start+15])),
             proposal16=len(seq)==16 and seq[15][8]==truth,
             proposal12=len(seq)>=12 and seq[11][8]==truth,
             proposal_errors=sum(sum(x!=y for x,y in zip(a[8],truth)) for a in seq)+49*(16-len(seq)))
    return s


def describe(rows):
    s = t42.describe(rows)
    if "proofs" in rows[0]:
        for k in ("proofs","bad_proofs","revoked","revisions","proposal12","proposal16"):
            s[k] = sum(r[k] for r in rows)
        s["proposal_errors"] = mean(r["proposal_errors"] for r in rows)
    return s


@lru_cache(None)
def draws(n):
    labels = tuple(range(n))
    rng = random.Random(4301)
    return [itemgetter(*rng.choices(labels,k=n)) for _ in range(10000)]


def contrast(x,y):
    diffs = [a-b for a,b in zip(x,y,strict=True)]
    n = len(diffs)
    if min(diffs)==max(diffs):
        ci = [diffs[0]]*2
    else:
        boot = sorted(sum(f(diffs))/n for f in draws(n))
        ci = [boot[249],boot[9749]]
    return dict(points=mean(diffs),ci=ci,better=sum(d>0 for d in diffs),
                lower=sum(d<0 for d in diffs),tied=diffs.count(0))


def paired(data,a,b):
    x,y = data[a],data[b]
    z = contrast([r["score"] for r in x],[r["score"] for r in y])
    z["harm_prevented"] = sum(not u["harm"] and v["harm"] for u,v in zip(x,y))
    z["harm_added"] = sum(u["harm"] and not v["harm"] for u,v in zip(x,y))
    for k in ("correct16","proposal16"):
        z[k+"_gained"] = sum(u[k] and not v[k] for u,v in zip(x,y))
        z[k+"_lost"] = sum(v[k] and not u[k] for u,v in zip(x,y))
    return z


def same_fork(r,arm):
    if r["error"] or arm["error"]:
        return
    require(r["obs"]==arm["obs"],"branch obs")
    for t,(p,q) in enumerate(zip(r["actions"],arm["actions"],strict=True)):
        require(p==q or (t==r["forced"][0] and p[0][1:]==q[0][1:]),"branch action")


def alternative_scores(rows,records,group):
    vals = [{} for _ in rows]
    for i in chunks():
        for n,k,r in read(forkfile(i)):
            require(i<=n<i+CHUNK and k not in vals[n],"alternative index")
            check(rows[n],"X",records["V"][n],"R",r,k)
            z = grade(rows[n],"X",r)
            vals[n][k] = [z["score"],z["correct16"],z["proposal16"],r["error"]]
            for a in "TR":
                if group["opportunities"][n][a]==k:
                    same_fork(r,records[a][n])
    dist = []
    for i,(d,o,b) in enumerate(zip(rows,group["opportunities"],vals)):
        u = group["V"][i]["score"]
        eligible = o and o["t"]+1<d["start"]+16
        require(set(b)==(set(o["choices"]) if eligible else set()),"coverage")
        all_scores = [z[0] for z in b.values()] or [u]
        different = [b[k][0] for k in o["diff"]] if eligible else [u]
        dist.append(dict(uniform=mean(all_scores),disagree=mean(different),best=max([u]+all_scores),
                         worst=min([u]+all_scores),alternatives=[[k,*v] for k,v in b.items()]))
    return dist


def score(write=False):
    seal("forks")
    rows = devices()
    summary,scores = {},{}
    for m in MODES:
        records = {a:read(path(m,a)) for a in ARMS}
        info,data = {},{}
        ops = [opportunity(d,r) for d,r in zip(rows,records["V"],strict=True)]
        for a in ARMS+"F":
            data[a] = []
            for n,d in enumerate(rows):
                r = records[a][n] if a!="F" else None
                if a=="V":
                    evidence(d,m,r)
                elif r:
                    check(d,m,records["V"][n],a,r)
                data[a].append(grade(d,m,r))
            info[a] = describe(data[a])
            if a!="F":
                us = sorted(u for r in records[a] for u in r["us"])
                info[a].update(frames=len(us),p95_us=us[math.ceil(len(us)*.95)-1] if us else None,
                               max_us=max(us,default=None),failures=sum(bool(r["error"]) for r in records[a]))
        info["pairs"] = {p:paired(data,*p) for p in ("TV","TR","TI","RV")}
        info["switched"] = sum(o is not None for o in ops)
        info["in_window"] = sum(o is not None and o["t"]+1<d["start"]+16 for d,o in zip(rows,ops))
        data["opportunities"] = ops
        if m=="X":
            dist = data["forks"] = alternative_scores(rows,records,data)
            info["branches"] = sum(len(x["alternatives"]) for x in dist)
            info["branch_errors"] = sum(bool(r[-1]) for x in dist for r in x["alternatives"])
            for k in ("uniform","disagree","best","worst"):
                values = [r[k] for r in dist]
                info[k] = dict(score=mean(values),T_minus=contrast([r["score"] for r in data["T"]],values))
            info["types"] = {kind:{a:describe([v for d,v in zip(rows,data[a]) if d["kind"]==kind])
                                   for a in ARMS+"F"} for kind in ("echo","notch")}
        scores[m],summary[m] = data,info
        print(m,info["switched"],info["in_window"],
              [(a,round(info[a]["score"],3),info[a]["harm"],info[a]["correct16"]) for a in ARMS],flush=True)
    x,b = summary["X"],summary["B"]
    primary = x["pairs"]["TV"]["ci"][0]>0
    specific = primary and x["uniform"]["T_minus"]["ci"][0]>0
    replace = (specific and x["T"]["score"]>=x["I"]["score"] and
               x["T"]["harm"]<=x["I"]["harm"] and b["T"]["harm"]<=b["V"]["harm"])
    summary.update(primary=primary,specific=specific,replace=replace)
    for k,v in (("summary",summary),("scores",scores)):
        p = HERE/(k+".json")
        if write:
            obj(p,v)
        require(load(p)==v,k)
    seal("scored",[HERE/"summary.json",HERE/"scores.json"])
    print("primary",x["pairs"]["TV"],"T minus uniform",x["uniform"]["T_minus"],"replace",replace)


if __name__=="__main__":
    score("--record" in sys.argv)
