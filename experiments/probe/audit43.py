"""Post-score reconstruction from raw probes, independent of grade and opportunity."""
import sys
from pathlib import Path
from collections import Counter
from fractions import Fraction
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials43 import *


def audit_one(d,m,a,r):
    old,goals,start = d["old"],d["goals"],d["start"]
    target = d[m] if m in ("X","K") else old
    seen = set()
    check_at = None
    version = 0
    first = None
    points = []
    require(r["error"] is None,"archive has an execution failure")
    for t,(act,why) in enumerate(r["actions"]):
        j,p,y,status,request,model,nb,mask,c,event,origin,margin = act
        if t:
            k,z = r["obs"][t-1]
        if status!=2:
            version,check_at = 0,None
            seen.clear()
        else:
            if seen and k not in seen and old[k]!=z and r["actions"][t-1][0][8][k]==z:
                version = t-1
            elif version and r["actions"][version][0][8][k]!=z:
                version = 0
            seen.add(k)
            if request=="recheck":
                check_at = t
        if a!="I":
            before = r["actions"][version][0][8] if version else old
            require(p==before and origin==version,"wrong adopted version")
            require((event=="validated")==bool(version and version==t-1),"validation date")
        if a=="V" and first is None and check_at and check_at<t and request=="test" and p!=c and old[j]==c[j]:
            options = [k for k in range(49) if k!=j and k not in seen]
            directed = [k for k in options if old[k]!=c[k]]
            if directed:
                first = dict(t=t,choices=options,diff=directed,default=j,
                             T=max(directed,key=lambda k:abs(old[k]-c[k])),
                             R=min(options,key=d["order"].index))
        if start<=t<start+16:
            hits = 0
            for i,g in enumerate(goals):
                row = slice(i*7,i*7+7)
                require(y[i]==min((abs(z-g),k) for k,z in enumerate(p[row]))[1],"control")
                hits += all(abs(z-g)>=abs(target[7*i+y[i]]-g) for z in target[row])
            points.append([0,14,28,42,57,71,85,100][hits])
    return first,points


def decompose(d,m,n,r,s,c):
    points = {}
    for a in ARMS:
        o,pts = audit_one(d,m,a,r[a])
        require(sum(pts)==s[a][n]["score"],"independent score")
        if a=="V":
            require(s["opportunities"][n]==o,"assignment")
        points[a] = pts
    v,t = s["V"][n],s["T"][n]
    delta = t["score"]-v["score"]
    o = s["opportunities"][n]
    if not o or o["t"]>=d["start"]+15:
        require(points["T"]==points["V"]==points["R"],"outside")
        c["late" if o else "no_switch"] += 1
        return
    u = o["t"]+1
    candidate = r["V"]["actions"][u-1][0][8]
    correct = candidate==W.truth(d,m,u)
    accepted = r["T"]["actions"][u][0][9]=="validated"
    hit = r["T"]["obs"][u-1][1]==candidate[o["T"]]
    require(accepted==hit and r["V"]["actions"][u][0][9]!="validated","new verification")
    label = "exact" if correct else "partial_pass" if accepted else "failed"
    c[label] += 1
    c[label+"_points"] += delta
    c[label+"_better"] += int(delta>0)
    c[label+"_worse"] += int(delta<0)
    c[label+"_exact_gain"] += t["correct16"]-v["correct16"]
    c["random_hits_disagreement"] += int(o["R"] in o["diff"])
    c["random_same"] += int(o["R"]==o["T"])
    c["first_step"] += points["T"][u-d["start"]]-points["V"][u-d["start"]]
    c["total"] += delta
    c["accepted_sensor_error"] += int(accepted and candidate[o["T"]]!=W.truth(d,m,u)[o["T"]])
    if m=="X":
        f = s["forks"][n]
        options = f["alternatives"]
        mean_score = Fraction(sum(z[1] for z in options),len(options))
        require(abs(float(mean_score)-f["uniform"])<1e-10,"exact uniform mean")
        c["different_location_matters"] += int(f["best"]!=f["worst"])
        c["can_improve"] += int(f["best"]>v["score"])
        c["can_worsen"] += int(f["worst"]<v["score"])
        c["only_one_difference"] += int(len(o["diff"])==1)
        c["best"] += int(f["best"]==t["score"])
        c["any_exact"] += int(v["correct16"] or any(z[2] for z in options))
        if v["proposal16"] and not t["proposal16"]:
            c["lost_proposal_points"] += delta
        if t["correct16"] and not v["correct16"]:
            c["more_adopted_points"] += delta


def audit(write=False):
    seal("scored")
    data = load(HERE/"scores.json")
    out = {}
    for m in MODES:
        records = {a:read(path(m,a)) for a in ARMS}
        c = Counter()
        for n,d in enumerate(devices()):
            decompose(d,m,n,{a:r[n] for a,r in records.items()},data[m],c)
        out[m] = dict(c)
        print(m,"checks",N,"first-step",c["first_step"],"later",c["total"]-c["first_step"])
    p = HERE/"audit.json"
    if write:
        obj(p,out)
    require(load(p)==out,"audit counts")
    seal("audit",[HERE/"audit43.py",p])


if __name__=="__main__":
    audit("--record" in sys.argv)
