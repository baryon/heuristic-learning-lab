"""用标量公式核对压缩递推，仅用随机生成的合法状态。"""
import time
start = time.process_time()
from random import Random
import policy as p
rng = Random(394)
N,Q = p.N,p.Q
maximum = 0
samples = steps = 0

def unpack(value, n=N*N):
    return list(memoryview(value.to_bytes(2*n,'little')).cast('H'))


def reveal(h,reverse):
    cols = [unpack(u,N) for u in p.quadrature(h,reverse)]
    for i in range(1,5):
        for j in range(1,i):
            assert len(set(zip(cols[i][5:30],cols[j][5:30])))==25
    return cols


def brute(s0,visible,F,w):
    now,second,third = visible
    result = {}
    for a,s1 in p.NEXT[s0]:
        result[a] = now[a]*Q*10000
        for x in range(30):
            if w[x]==0:
                continue
            best = 0
            for b,s2 in p.NEXT[s1]:
                v = second[b]*Q*100
                for y in range(30):
                    v += w[y]*max(third[c]*Q+F[s3][x*N+y] for c,s3 in p.NEXT[s2])
                best = max(best,v)
            result[a] += best*w[x]
    return result


for stress in (False,True):
    w = ([5]*5+[3]*25 if stress else [0]*5+[4]*25)+[0,0]
    for rev in (False,True):
        layers = p.forecast(stress,rev)
        for h in range(2,p.DEPTH+1):
            X = reveal(h,rev)
            Y = reveal(h-1,rev)
            full = {s:unpack(q) for s,q in layers[h].items()}
            unit,tail = p.tails(stress)[h-2]
            base = min(tail.values())
            blind = {s:unpack(q) for s,q in p.pair_values(h,unit,tail,rev).items()}
            for values in (full,blind):
                maximum = max(maximum,max(max(row) for row in values.values())+5*Q)
                assert maximum*100 < 65536
                assert min(min(row) for row in values.values()) == min(row[0] for row in values.values())
            if h>2:
                low=min(row[0] for row in before.values())
            for s,actions in p.NEXT.items():
                for _ in range(12):
                    x,y=rng.randrange(N),rng.randrange(N)
                    b = max(X[d][x]+Y[e][y]+((tail[t]-base)*Q+unit//2)//unit
                            for d,v in actions for e,t in p.NEXT[v])
                    assert blind[s][x*N+y] == b
                    f = b
                    if h>2:
                        f = (50+sum(w[z]*max(X[d][x]+before[t][y*N+z]-low
                                             for d,t in actions) for z in range(N)))//100
                    assert full[s][x*N+y] == f
                    samples+=1
            if h in (3,17):
                initial = rng.choice(list(p.NEXT))
                visible = [(0,)+tuple(rng.randint(1,5) for i in range(4)) for _ in range(3)]
                assert brute(initial,visible,full,w)==p.reduced_scores(initial,visible,layers[h],stress)
                steps+=2
            before=full
print('decisions',steps,'bound',maximum,'pairs',samples,'cpu',time.process_time()-start)
