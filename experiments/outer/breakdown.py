"""Exploratory, post-test: where did the second versions lose on novel changes?"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import LABS, REC, ROOT, check, get_cohort, load, read_trial, world


def split():
    data = {r: [read_trial("test",r+n)["novel"] for n in ("1","2")] for r in LABS}
    counts = {key:Counter() for key in ("both","known_only","novel_only","neither")}
    for block,kind,seed,first in get_cohort("test").values():
        if kind!="novel":
            continue
        for i, (x,y,z) in enumerate(world.samples(kind,seed,first)):
            if i+1 < first:
                continue
            old = world.truth(x,"same")
            known = world.truth(x,"drift") != old
            novel = z != old
            key = ("neither","novel_only","known_only","both")[2*known+novel]
            counts[key]["steps"] += 1
            for role,(before,after) in data.items():
                for field in ("hit","clean"):
                    counts[key][role+"_"+field] += (int(after[block][field][i])
                                                   - int(before[block][field][i]))
    return counts


if __name__=="__main__":
    totals = load(ROOT/"summary.json")["comparisons"]
    counts = split()
    for role in LABS:
        row = totals[f"{role}2-{role}1"]["novel"]
        check(sum(c[role+"_hit"] for c in counts.values()) == row["gain"]-row["loss"], "net")
    for key,c in counts.items():
        print(key,dict(c))
