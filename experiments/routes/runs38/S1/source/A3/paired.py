"""与父版在新独立生成局上的配对检验。"""
import time
start=time.process_time()
import random, resource, runpy
from evaluate import frame, moves, policy
old=runpy.run_path('../2/policy.py')
def run(stress,rows,decide):
    cd=(0,)*4
    score=0
    for t in range(20):
        a,_=decide(frame(stress, cd,t,score,rows[t:t+3]))
        score+=rows[t][a]
        cd=dict(moves(cd))[a]
    return score
for stress,count in [(True,120),(False,40)]:
    rng=random.Random(80027+stress)
    wins=[0,0]
    total=[0,0]
    gain=loss=0
    for _ in range(count):
        rows=[]
        for t in range(20):
            vals=[rng.randrange(1,6)]*4 if stress and rng.randrange(4)==0 else [rng.randrange(1,6) for _ in range(4)]
            rows.append([0]+vals)
        rows+=[[0]*5]*2
        for key in ('_moves','_tail'):
            old[key].cache_clear()
            getattr(policy,key).cache_clear()
            if key in old: old[key].cache_clear()
        for key in ("_gains","_raw_tail","_distribution","_kernel","_second","_suffix","_blocks"):
            getattr(policy,key).cache_clear()
            if key in old: old[key].cache_clear()
        scores=[run(stress,rows,d) for d in (old['decide'],policy.decide)]
        for j,x in enumerate(scores):
            total[j]+=x
            wins[j]+=x>=76
        gain+=scores[0]<76<=scores[1]
        loss+=scores[1]<76<=scores[0]
    print(stress,count,wins,total,'gain,loss',gain,loss,flush=True)
print('steps',160*40,'cpu',time.process_time()-start,'peak',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
