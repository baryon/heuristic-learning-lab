"""Independent reconstruction of the evidence, detection and opportunities missed."""
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics41 import *


def diagnose(write=False):
    seal("scored")
    cases = draw(True)
    scores = load(HERE/"scores.json")
    # T39 developer's independently reconstructed family, with its original ordering.
    t39 = list(map(tuple,lab.respond([])))
    require(len(set(t39))==7056 and set(t39)==set(W.catalogue()),"original family")
    cells = [[set() for _ in range(10)] for _ in range(49)]
    for i,t in enumerate(t39):
        for j,z in enumerate(t):
            cells[j][z].add(i)
    result = {}
    for m in MODES:
        subset = result[m] = {}
        for a in ARMS:
            stats = scores[m][a]
            traces = load(path(a,m))
            cohorts = {"all":list(range(N))}
            if m=="X":
                cohorts.update({kind:[i for i,d in enumerate(cases) if d["kind"]==kind]
                                for kind in ("notch","echo")})
            for i,(d,r,s) in enumerate(zip(cases,traces,stats,strict=True)):
                if r["error"]:
                    continue
                first_bad = next((j for j,(k,v) in enumerate(r["obs"],1) if d["old"][k]!=v),None)
                threshold = VERSIONS[a][0]
                alarm = next((j for j,(act,_) in enumerate(r["decisions"]) if act[3]==2),None)
                predicted = None
                if first_bad and (m in "KX" or int(m[1:])>=threshold) and first_bad+threshold-1<=LIMIT:
                    predicted = first_bad+threshold-1
                require(predicted==alarm,"confirmation threshold")
                repeat_limit = min(threshold,int(m[1:])+1) if m.startswith("E") else threshold
                for n in range(1,min(repeat_limit,(LIMIT+1-first_bad) if first_bad else 0)):
                    require(r["obs"][first_bad+n-1][0]==r["obs"][first_bad-1][0],"repeat")
                if first_bad and m in ("K","X"):
                    left = None
                    for t in range(first_bad,d["start"]+16):
                        j,z = r["obs"][t-1]
                        subset_ids = cells[j][z]
                        left = subset_ids.copy() if left is None else left.intersection(subset_ids)
                        latency = t-d["start"]+1
                        if latency in (12,16):
                            require(len(left)==s["whole"+str(latency)],"full-family contradiction")
                        require(bool(left)==(s["rejected"] is None or latency<s["rejected"]),"timing")
                target = d[m] if m in ("K","X") else d["old"]
                err = cost = 0
                for act,_ in r["decisions"][d["start"]:d["start"]+16]:
                    err += sum(x!=y for x,y in zip(target,act[1]))
                    cost += 100-W.hits(target,d["goals"],act[2])*100//7
                require(err==s["errors"] and cost==s["loss"],"repair cost")
            subset[a] = {}
            for label,ids in cohorts.items():
                counts = Counter()
                for i in ids:
                    s = stats[i]
                    for k in ("suspicion","alarm","change","unfit","rejected","profile","restored"):
                        if s[k] is not None and s[k]<=12:
                            counts[k] += 1
                    for k in ("loss","errors"):
                        delta = s[k]-scores[m]["F"][i][k]
                        counts[k+("_improved" if delta<0 else "_worse" if delta>0 else "_tie")] += 1
                        counts[k+"_delta"] += delta
                    if s["correct12"] and not s["correct16"]:
                        counts["relapse"] += 1
                    if not s["correct12"]:
                        if s["suspicion"] is None or s["suspicion"]>12:
                            counts["no_signal"] += 1
                        elif s["alarm"] is None or s["alarm"]>12:
                            counts["pending"] += 1
                        elif s["local12"]:
                            counts["old_still_fits"] += 1
                        else:
                            counts["unresolved"] += 1
                subset[a][label] = dict(counts)
    f = HERE/"audit.json"
    if write:
        obj(f,result)
    require(result==load(f),"diagnostic")
    seal("audit",[HERE/"audit41.py",f])
    print("A on X",result["X"]["A"]["all"])


if __name__=="__main__":
    diagnose("--record" in sys.argv)
