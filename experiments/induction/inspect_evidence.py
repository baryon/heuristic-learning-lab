"""Descriptive analysis of already committed predictions. No additional trials or selection."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def explain(i,m):
    s = load(ROOT/"freeze.json")[i]
    count = load(folder(i)/"identifiability.json")
    truth = load(folder(i)/"oracle.json")
    vs = {a:v for a,v in s["best"].items() if v}
    if "A" in vs:
        vs.update({"A"+k:vs["A"]+k for k in "BC"})
    active = rows(i,"blind",vs["A"]) if "A" in vs else None
    family = set(J.population())-retired()
    result = {}
    for a,v in vs.items():
        cohort = [(n,r,count[v][n]) for n,r in enumerate(rows(i,"blind",s["mapping"][v]))
                  if r["ok"] and r["variant"]==m]
        if not cohort:
            continue
        # A uniform prior on non-demo tables, ignoring other devices drawn without replacement.
        ceiling = [mean(1/c[j] for n,r,c in cohort) for j in range(8)]
        bits = [mean(math.log2(c[j]/c[j+1]) for n,r,c in cohort) for j in range(7)]
        consistency = [sum(tuple(r["decisions"][j][0][1]) in family for n,r,c in cohort) for j in range(8)]
        losses = [n+1 for n,r,c in cohort if r["status"]=="lost" and r["exact"]]
        false_success = [n+1 for n,r,c in cohort if r["status"]=="won" and not r["exact"]]
        ambiguous = [n+1 for n,r,c in cohort if c[-1]>1 and not r["exact"]]
        unique = [n+1 for n,r,c in cohort if c[-1]==1 and not r["exact"]]
        witness = None
        for n,r,c in cohort:
            if c[-1]<2 or r["exact"] or not active or not active[n]["exact"]:
                continue
            other = r["decisions"][-1][0][1]
            if tuple(other) not in family or any(other[k]!=v for k,v in r["visible"]):
                continue
            actual = truth[n]["truth"]
            split = next((j for j,_ in active[n]["visible"] if other[j]!=actual[j]),None)
            if split is None:
                continue
            witness = dict(id=n+1,truth=actual,alternative=other,observed=r["visible"],
                           remaining=c,active_remaining=count[vs["A"]][n],
                           first_distinguishing_active_probe=split,actual=actual[split],predicted=other[split])
            break
        result[a] = dict(size=len(cohort),uniform_reference=ceiling,bits_per_reading=bits,
                         ambiguous_missed=ambiguous,only_candidate_missed=unique,
                         control_wins_without_exact=false_success,control_losses_despite_exact=losses,
                         predictions_in_family=consistency,example=witness)
    return result


def derive(write=False):
    record("summary")
    d = {i:{m:explain(i,m) for m in MODES} for i in REPS}
    p = ROOT/"evidence.json"
    if write:
        obj(p,d)
    require(load(p)==d,"derived observations")
    record("evidence",[p])


if __name__=="__main__":
    derive("--write" in sys.argv)
