import time
import policy as p
from collections import Counter

for stress in (False,True):
    q = p._rule(stress)
    assert sum(w for _,w in q)==100
    assert {tuple(6-v for v in x[1:]) for x,w in q} == {x[1:] for x,w in q}
    for i in range(1,5):
        for j in range(1,i):
            pair=Counter((x[i],x[j]) for x,w in q[:25])
            assert len(pair)==25
    for n in (6,7,13):
        reuse = {},{},{},{}
        for c in ((0,0,0,0), (0,2,0,1), (1,0,1,4)):
            old,new=p._reveal(c, n, stress, reuse)
            assert all(x+1e-8>=y for x,y in zip(new,old))
            for idx in (0,37,91,237,300):
                x=q[idx//len(q)][0]
                y=q[idx%len(q)][0]
                v=sum(w*max(x[a]+y[b]+z[j]+p._tail(n-6,f,stress)
                            for a,d in p._moves(c) for b,e in p._moves(d) for j,f in p._moves(e))
                      for z,w in p._draws(stress))/2500
                assert abs(v-new[idx])<1e-8
print('OK CPU',time.process_time())
