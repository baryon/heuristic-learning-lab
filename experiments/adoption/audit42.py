"""Post-score checks and mechanism counts. No calls to decide() or grade()."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *


def control(table,goals):
    return digits(min((abs(int(v)-g),j) for j,v in enumerate(table[7*i:7*i+7]))[1]
                  for i,g in enumerate(goals))


def check_one(d,m,batch,saved,c):
    shared = batch["I"]
    steps = shared["proposals"]
    obs = shared["obs"]
    b = W.Adoption(d,m)
    h = hashlib.sha256()
    old = digits(d["old"])
    goals = d["goals"]
    start = d["start"]
    end = start+15
    fixed = control(old,goals)
    totals = Counter()
    current = {a:[] for a in ARMS}
    used = set()
    revoked = False
    last = None
    margin = 0
    status = Counter()
    for t,(j,state,req,model,nb,mask,p,reason) in enumerate(steps):
        require(not t or obs[t-1]==b.obs[-1],"reading")
        h.update(b.image()+encode(steps[t]))
        table,cmd,*_ = shared["decisions"][t]
        require(table==p,"immediate")
        b.step([j,list(map(int,p)),list(map(int,cmd)),state,req,model,nb,mask,list(map(int,p)),*shared["decisions"][t][2:]])
        if t<start:
            require(state==0 and p==old,"early alarm")
        expect = {a:(old,"old",0,0) for a in ARMS}
        window = start<=t<=end
        if state!=2:
            require(p==old,"unexpected proposal")
            used.clear()
            last = None
            margin = 0
        else:
            k,value = obs[t-1]
            z = str(value)
            if not used:
                since = t
            fresh = k not in used
            pred = steps[t-1][6]
            valid = fresh and t>since and pred[k]==z!=old[k]
            if t>since:
                margin = 3*margin/4 + int(pred[k]==z)-int(old[k]==z)
            if valid:
                last = t-1
                event = "validated"
                if window:
                    c["proofs"] += 1
                    c["different_versions"] += int(pred!=p)
                    c["incorrect_proofs"] += int(pred!=digits(W.truth(d,m,t)))
                    c["sensor_wrong_on_proof"] += int(value!=W.truth(d,m,t)[k])
            elif last is not None and steps[last][6][k]!=z:
                last = None
                event = "revoke"
                if window:
                    revoked = True
            else:
                event = "keep" if last is not None else "wait"
            used.add(k)
            edits = dict(obs[since-1:t])
            local = digits(edits.get(i,v) for i,v in enumerate(old))
            expect["I"] = (p,"now",t,0)
            expect["L"] = (local,"patch",t,0)
            expect["V"] = (steps[last][6] if last is not None else old,event,last or 0,0)
            expect["D"] = ((p,"prefer-new",t,margin) if margin>0 else (old,"prefer-old",0,margin))
        true = W.truth(d,m,t)
        scores = {}
        for a,(wanted,ev,stamp,adv) in expect.items():
            q,y,e,s,r = batch[a]["decisions"][t]
            require((q,e,s,r)==(wanted,ev,stamp,adv),"decision "+a)
            require(control(q,goals)==y,"tie breaking")
            if window:
                scores[a] = 100*W.hits(true,goals,list(map(int,y)))//7
                totals[a] += scores[a]
                current[a].append(q==digits(true))
                if ev!="old":
                    status[ev] += 1
        if window:
            totals["F"] += 100*W.hits(true,goals,list(map(int,fixed)))//7
            c["delta_"+expect["V"][1]] += scores["V"]-scores["I"]
    require(b.obs==obs and b.tick==LIMIT and b.status in ("won","lost"),"episodes")
    for a in ARMS:
        row = batch[a]
        require(not row["error"] and row["common"]==h.hexdigest(),"shared evidence")
        require(current[a][11]==saved[a]["correct12"] and current[a][-1]==saved[a]["correct16"],"exact")
    for a in ARMS+"F":
        require(totals[a]==saved[a]["score"] and (totals[a]<totals["F"])==saved[a]["harm"],"score")
    c["revoked"] += int(revoked)
    c["ever_validated"] += int(bool(status["validated"]))
    c["never_validated_and_I_benefits"] += int(not status["validated"] and totals["I"]>totals["F"])
    c["never_validated_and_I_harms"] += int(not status["validated"] and totals["I"]<totals["F"])
    c["never_validated_and_I_higher"] += max(0,totals["I"]-totals["F"]) if not status["validated"] else 0
    c["never_validated_and_I_lower"] += max(0,totals["F"]-totals["I"]) if not status["validated"] else 0
    c["revoked_after_final_proof"] += int(bool(status["validated"]) and not saved["V"]["correct16"]
                                          and batch["V"]["decisions"][end][3]==0)
    if m in ("X","K"):
        i,v = current["I"][-1],current["V"][-1]
        c["both" if i and v else "I_only" if i else "V_only" if v else "neither"] += 1
        if i and not v:
            # First frame of the final run of correct I tables. Can this
            # version still get a fresh discriminating reading by the deadline?
            t0 = start+1+max([-1]+[k for k,ok in enumerate(current["I"]) if not ok])
            readings = obs[t0:end]
            changes = {j for j,z in enumerate(d[m]) if z!=d["old"][j]}
            measured = {j for j,z in obs[since-1:t0]}
            require(not any(j in changes-measured for j,z in readings),"missed valid reading")
            cause = ("no_time" if t0==end else "already_sampled" if changes<=measured
                     else "not_targeted")
            c["miss_"+cause] += 1
            c["miss_"+("no_proof" if not status["validated"] else
                       "back_to_old" if last is None else "using_partial")] += 1
    if m=="B" and status["validated"]:
        c["validated_and_harmed"] += int(totals["V"]<totals["F"])


def audit(write=False):
    seal("scored")
    scores = load(HERE/"scores.json")
    report = {}
    for phase,modes in PHASES.items():
        report[phase] = {}
        devices = cases(phase)
        for m in modes:
            c = Counter()
            data = {a:load(location(phase,m,a)) for a in ARMS}
            for i,d in enumerate(devices):
                check_one(d,m,{a:data[a][i] for a in ARMS},
                          {a:scores[phase][m][a][i] for a in ARMS+"F"},c)
            require(sum(x for k,x in c.items() if k.startswith("delta_"))==
                    sum(r["score"] for r in scores[phase][m]["V"])-
                    sum(r["score"] for r in scores[phase][m]["I"]),"delta")
            report[phase][m] = dict(c)
            print(phase,m,"audited",N,"proofs",c["proofs"],"reversions",c["revoked"],flush=True)
    p = HERE/"audit.json"
    if write:
        obj(p,report)
    require(load(p)==report,"audit")
    seal("audit",[HERE/"audit42.py",p])


if __name__=="__main__":
    audit("--record" in sys.argv)
