import time
start = time.process_time()
from evaluate import moves
from functools import lru_cache
from collections import Counter
import policy
for stress in (True,False):
    horizon=5
    state=(0,2,1,4)
    values=((0,3,3,4,2),(0,2,2,3,3),(0,5,4,3,3))
    scenarios = []
    for q in range(3):
        rows=policy._quadrature(q)
        for i in range(1,5):
            for j in range(1,i):
                assert len(set((r[i],r[j]) for r in rows[:25]))==25
        w=[(3 if stress else 4)]*25+[(5 if stress else 0)]*5
        scenarios.append(list(zip(rows,w)))
    unit=policy._UNIT[horizon]
    @lru_cache(None)
    def last(s):
        return [(a,(32*policy._tail(stress,t,horizon,None)[1]+unit//2)//unit) for a,t in moves(s)]
    @lru_cache(None)
    def path(s):
        return [(d,e,last(w)) for d,t in moves(s) for e,w in moves(t)]
    @lru_cache(None)
    def after3(s,x,y):
        intercepts=[-1]*5
        for d,e,tail in path(s):
            base=32*(x[d]+y[e])
            for f,v in tail: intercepts[f]=max(intercepts[f],base+v)
        return sum(wz*max(32*z[f]+v for f,v in enumerate(intercepts) if v>=0)
                   for z,wz in scenarios[2])
    @lru_cache(None)
    def after2(s,x):
        return sum(wy*max(3200*values[2][c]+after3(t,x,y) for c,t in moves(s))
                   for y,wy in scenarios[1])
    ref={}
    for a,s in moves(state):
        ref[a]=32000000*values[0][a]+sum(wx*max(320000*values[1][b]+after2(t,x) for b,t in moves(s))
                     for x,wx in scenarios[0])
    assert ref==policy._six(stress,state,values,horizon)
print('cpu',time.process_time()-start)
