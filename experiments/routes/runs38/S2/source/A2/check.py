"""用独立公开规则序列测试时延及决策合法性。"""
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


def check(n, seed):
    rng = random.Random(seed)
    delays = [[] for _ in range(20)]
    wins = pts = 0
    for _ in range(n):
        for name in ('_risk','_points','_tail','_pair','_corrected','_slots','_usable','_draws','_moves'):
            if hasattr(p, name):
                getattr(p, name).cache_clear()
        seq = [(0,) + ((rng.randint(1,5),)*4 if rng.randrange(4)==0 else
                       tuple(rng.randint(1,5) for _ in range(4))) for _ in range(20)]
        score = play(seq,True,delays)
        wins += score >= 76
        pts += score
    print(n,wins,pts)
    for i in (20,10,5,4,0):
        values=sorted(delays[i-1] if i else sum(delays,[]))
        print('remaining',i or 'all','ms avg,p95,max',*[round(x*1000,4) for x in
              (sum(values)/len(values),values[math.ceil(0.95*len(values))-1],values[-1])])
    print('sim_steps',n*20,'CPU',time.process_time())


if __name__=='__main__':
    check(int(sys.argv[1]),int(sys.argv[2]))
