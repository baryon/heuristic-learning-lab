"""块内动作穷举基准，及所有可达冷却上得分分布的归一化核对。"""
import time
start=time.process_time()
from itertools import product
from collections import Counter
from evaluate import moves,policy
states={(0,)*4}
for i in range(4):
    states.update({after for s in states for a,after in moves(s)})
for stress in (True,False):
    for state in states:
        for n in (0,1,2,3,7,15):
            p,v=policy._distribution(stress,state,n)
            total=expected=0
            for j in range(5*n+1):
                prob,exp=policy._raw_tail(stress,state,n,j)
                assert prob==policy._UNIT[n]-total
                assert exp==v
                count=p&policy._MASK
                p>>=policy._BITS
                total+=count
                expected+=count*j
            assert p==0 and expected==v and total==policy._UNIT[n]
print('states',len(states),flush=True)
def options(stress):
    for points in product(range(1,6),repeat=4):
        w=3+125*(len(set(points))==1) if stress else 4
        yield (0,)+points,w
for stress,s in [(True,(0,)*4),(False,(1,0,1,0))]:
    paths=[(a,b,after) for a,nxt in moves(s) for b,after in moves(nxt)]
    data=list(options(stress))
    counts=Counter()
    for x,w in data:
        for y,v in data:
            best=max((x[a]+y[b],-sum(after),-b,-a,after) for a,b,after in paths)
            counts[best[0],best[4]]+=w*v
    verify=Counter()
    for after,poly,mass,expected in policy._kernel(stress,s):
        for j in range(11):
            verify[j,after]+=poly&policy._MASK
            poly>>=policy._BITS
    assert counts==verify
print('integrals ok cpu',time.process_time()-start)
