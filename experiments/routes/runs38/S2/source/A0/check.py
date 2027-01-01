"""用独立公开规则序列检查 RGB 决策、贪心和全程预知的上界。"""
import functools
import random
import sys
import time
import math

import policy as p


def pixels(s, seq, i, c, pts):
    out = bytearray()
    off = bytes.fromhex('101B30')
    def run(k, n, color):
        out.extend(bytes.fromhex(color) * k + off * (n-k))
    for j in range(4):
        run(c[j], 4, 'F25F5C')
        run(1, 1, 'BC83FA' if s else 'FAFAFA')
        for k, color in enumerate(('FFD166','3ED9D0','609AF8')):
            run(seq[i+k][j+1] if i+k < 20 else 0, 5, color)
    run(i, 20, 'FAFAFA')
    run(pts, 100, '61D995')
    return bytes(out)


def next_c(c, a):
    return tuple(a if j+1==a else max(0,x-1) for j,x in enumerate(c))


def play(seq, s, delays, greedy=False):
    c = (0,)*4
    pts = 0
    for i,x in enumerate(seq):
        if greedy:
            a = max([0]+[k+1 for k,t in enumerate(c) if not t],key=x.__getitem__)
        else:
            rgb = pixels(s, seq, i, c, pts)
            t = time.perf_counter()
            a, reason = p.decide(rgb)
            delays[19-i].append(time.perf_counter() - t)
            assert type(a) is int and 0 <= a <= 4 and reason and (not a or c[a-1]==0)
        pts += x[a]
        c = next_c(c, a)
    return pts


# 全知上界只对固定分值序列做图上最大路求和。
def oracle(seq):
    layer = {(0,)*4: 0}
    edges = 0
    for x in seq:
        nxt = {}
        for c,score in layer.items():
            for a,d in p._moves(c):
                new = score+x[a]
                if new > nxt.get(d,-1):
                    nxt[d] = new
                edges += 1
        layer = nxt
    return max(layer.values()), edges


def check(rng, s):
    for _ in range(50):
        z=[rng.random()*8 for _ in range(5)]
        val = sum(w*max(a+b for a,b in zip(z,x)) for x,w in p._draws(s))/2500
        assert abs(p._mean(z,s) - val) < 1e-8
        z=[int(k) for k in z]
        need=rng.randint(1,14)
        vals=[(w,max(a+b for a,b in zip(z,x))) for x,w in p._draws(s)]
        assert p._finish(z,need,s) == (sum(w for w,x in vals if x>=need),sum(w*x for w,x in vals))


def run(n, seed):
    rng = random.Random(seed)
    edges = 0
    delays = [[] for _ in range(20)]
    for s in (False,True):
        check(rng,s)
        wins=[0,0,0]
        sums=[0,0,0]
        for _ in range(n):
            seq = [(0,) + ((rng.randint(1,5),)*4 if s and rng.randrange(4)==0 else
                           tuple(rng.randint(1,5) for _ in range(4))) for _ in range(20)]
            bound, count = oracle(seq)
            edges+=count
            scores = (play(seq,s,delays,True),play(seq,s,delays),bound)
            assert bound >= max(scores)
            for j,x in enumerate(scores):
                wins[j] += x>=76
                sums[j] += x
        print('stress',s,'wins',wins,'means',[x/n for x in sums],flush=True)
    for i in (20,10,5,4,0):
        values=sorted(delays[i-1] if i else sum(delays,[]))
        print('remaining',i or 'all','ms avg,p95,max',*[round(x*1000,4) for x in
              (sum(values)/len(values),values[math.ceil(0.95*len(values))-1],values[-1])])
    print('sim_steps',n*120,'oracle edges',edges,'CPU',time.process_time())


if __name__=='__main__':
    run(int(sys.argv[1]),int(sys.argv[2]))
