"""用不同次序积分和全枚举第四拍校验合并算法。"""
import time
start=time.process_time()
from itertools import product
from evaluate import moves
import random
import policy
rng=random.Random(78231)
count=0
for stress in (True,False):
    for n in (0,1,2,3,7,15):
        cd=(0,0,0,0) if n==15 else rng.choice(((0,0,1,1),(0,0,0,0),(1,2,1,0),(1,0,1,0)))
        values=[(0,)+tuple(rng.randint(1,5) for _ in range(4)) for _ in range(3)]
        need=None if n>3 else 4*(n+5)
        actual=policy._plan(stress,cd,values,n,need)
        count+=1
        answers=[]
        for a,sa in moves(cd):
            p=e=0
            for row in product(range(1,6), repeat=4):
                w=(3+125*(len(set(row))==1)) if stress else 4
                prob,score=max(policy._forecast(stress,sb,(None,values[2],(0,)+row),values[0][a]+values[1][b],n,need)
                              for b,sb in moves(sa))
                p+=w*prob
                e+=w*score
            answers.append((p,e,values[0][a],-a))
        assert actual==-max(answers)[-1], (actual,answers)
print('ok',count,'cpu',time.process_time()-start)
