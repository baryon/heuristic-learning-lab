import time
start=time.process_time()
from evaluate import moves,frame
import policy,random,itertools
rng=random.Random(8923)
rows=[(0,)+r for r in itertools.product(range(1,6),repeat=4)]
count=0
for stress in (True,False):
    weights=[4 if not stress else 3+125*(len(set(r[1:]))==1) for r in rows]
    for n in (0,2):
        for need in (None,19+3*n):
            for state in ((1,1,0,4),(0,0,0,0),(0,2,2,3)):
                third=rng.choice(rows)
                unit=policy._UNIT[n]
                vals=policy._options(stress,state,third,7,n,need,unit)
                for j in (0,624,321,rng.randrange(625)):
                    fourth=rows[j]
                    table=[[-1]*6 for _ in range(5)]
                    for c,s in moves(state):
                        for d,t in moves(s):
                            for e,w in moves(t):
                                for y in (range(1,6) if e else (0,)):
                                    value=7+third[c]+fourth[d]+y
                                    a,b=policy._tail(stress,w,n,None if need is None else need-value)
                                    table[e][y]=max(table[e][y],a*128*policy._UNIT[n+2]+b+value*unit)
                    expect=sum(p*max(table[i][v] for i,v in enumerate(row)) for row,p in zip(rows,weights))
                    assert expect==policy._fifth(stress,vals[j],need,unit)
                    count+=1
print('cases',count,'cpu',time.process_time()-start)
