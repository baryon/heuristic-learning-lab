"""检查尾部裁剪、末局和最大效用分布。"""
import time
start = time.process_time()
import json, random
import policy as p
import untrimmed as full
from itertools import product
import runpy
old = runpy.run_path('../0/policy.py')
rng = random.Random(407)
steps = 0
outcomes = list(product(range(5),repeat=4))
for stress in (False,True):
    for i in range(100):
        row = [rng.randrange(25)]
        for j in range(4):
            row.extend(sorted(rng.randrange(25) for _ in range(5)) if rng.randrange(2) else [-1]*5)
        result = sum((128 if stress and len(set(v))==1 else 3 if stress else 4)*
                     max(row[0],*(row[1+5*j+u] for j,u in enumerate(v))) for v in outcomes)
        assert result == p.average(row,stress)
    for k,((unit,V),(_,U)) in enumerate(zip(p.tails(stress),full.tails(stress))):
        for s,v in V.items():
            floor=max(0,5*k-24)
            assert v[floor:]==list(U[s][floor:]) or v==U[s]
    for i in range(120):
        state = rng.choice(list(p.NEXT))
        visible = [(0,)+tuple(rng.randint(1,5) for _ in range(4)) for _ in range(3)]
        remaining = rng.randint(3,5)
        deficit = rng.randint(0,remaining*5+1)
        args=(state,visible,remaining,stress,deficit)
        assert p.choose(*args)==old['choose'](*args)
        steps += 2
print('verified',steps,'cpu',time.process_time()-start)
