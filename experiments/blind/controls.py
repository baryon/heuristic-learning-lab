"""Host-side diagnostic. The worker still receives only RGB bytes."""
import argparse
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from organize import (ROOT,SKILLS,TASK,package_name,obj,require,load,load_task,sha)
from run import Worker


def weave(judge,supply,order):
    target = [None]*36
    for slot,color in zip(order,supply,strict=True):
        judge._weave(target,slot,color)
    return target


def actions(policy,game,n):
    w = Worker(policy,len(game.image()))
    trail = []
    try:
        require(w.receive()==b"seccomp","sandbox")
        for _ in range(n):
            image = game.image()
            decision = w.decide(image)
            trail.append((image,decision))
            game.step(decision[0])
    finally:
        w.close()
    return trail


def audit(policy):
    judge = load_task(TASK)
    supply = list(judge._THREADS)*3
    order = list(range(12))
    target = weave(judge,supply,order)
    assert supply[10]!=supply[11]
    other = supply[:10]+supply[10:][::-1]
    swapped = order[:10]+order[10:][::-1]
    require(target==weave(judge,other,swapped),"both targets reachable")
    paired = []
    for preview in (5,2):
        n = 11-preview
        first,second = [judge._Loom(target,t,preview) for t in (supply,other)]
        a,b = [actions(policy,game,n) for game in (first,second)]
        require(a==b and first.image()!=second.image(),"hidden suffix affected decisions or no reveal")
        paired.append(dict(preview=preview,equal_actions=[d[0] for _,d in a]))
    rng = Random(3001)
    choices = []
    for _ in range(24):
        rng.shuffle(order)
        img = judge._Loom(weave(judge,supply,order),supply,5)
        choices.append(actions(policy,img,1)[0][1][0])
    return dict(policy=sha(policy),paired=paired,same_supply_first_choices=choices,
                distinct=len(set(choices)))


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--record",action="store_true")
    data = audit(SKILLS/package_name()/"scripts/policy.py")
    dest = ROOT/"offline/controls.json"
    if cli.parse_args().record:
        obj(dest,data)
    require(load(dest)==data,"controls")
    print(data)
