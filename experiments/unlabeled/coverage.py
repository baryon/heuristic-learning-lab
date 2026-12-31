"""Post-hoc coverage check. Candidate rows may have identical effects."""
import sys
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import program
from setup import ROLES, seeds
from world import HIDDEN, TOOLS, observe, sample


def coverage(role):
    _,_,fit = program(role)
    ns = fit.__globals__
    pool,evaluate = (ns["_models"],ns["_roll"]) if role=="B" else (ns["_ruleset"],ns["_run"])
    tests = ["".join(t) for t in product(TOOLS,repeat=5)]
    for seed in seeds():
        tests.extend(sample(seed)[2])
    matches = {}
    for kind in HIDDEN:
        answers = [(t,observe(t,kind)) for t in tests]
        matches[kind] = [i for i,m in enumerate(pool)
                         if all(evaluate(m,t)==y for t,y in answers)]
    return len(pool),matches


if __name__=="__main__":
    for r in ROLES:
        print(r,coverage(r))
