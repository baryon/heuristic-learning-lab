"""独立生成合法观测，检查决策接口、平均表现及耗时。参数为每档局数。"""
import time
start = time.process_time()
from random import Random
import resource
import sys
import policy

bg = bytes.fromhex('101B30')
red = bytes.fromhex('F25F5C')
white = bytes.fromhex('FAFAFA')
green = bytes.fromhex('61D995')
purple = bytes.fromhex('BC83FA')
colors = [bytes.fromhex(c) for c in ('FFD166','3ED9D0','609AF8')]

def bar(n, color, width):
    return color * n + bg * (width - n)

def draw(board, cds, score, tick, stress):
    buf = b''
    for i,cd in enumerate(cds):
        buf += bar(cd,red,4) + (purple if stress else white)
        for j in range(3):
            value = board[tick+j][i] if tick+j < 20 else 0
            buf += bar(value,colors[j],5)
    return buf + bar(tick,white,20) + bar(score,green,100)

def randomplay(stress, n, rng):
    first, later, scores = [], [], []
    for _ in range(n):
        board = []
        for t in range(20):
            if stress and rng.randrange(4) == 0:
                board.append([rng.randint(1,5)]*4)
            else:
                board.append([rng.randint(1,5) for _ in range(4)])
        cds = [0]*4
        score = 0
        policy.tails.cache_clear()
        policy.projection.cache_clear()
        policy.forecast.cache_clear()
        for tick in range(20):
            rgb = draw(board,cds,score,tick,stress)
            begin = time.process_time_ns()
            a, msg = policy.decide(rgb)
            duration = (time.process_time_ns()-begin) / 1e6
            (first if tick == 0 else later).append(duration)
            assert type(a) is int and 0 <= a <= 4 and type(msg) is str and msg and '\n' not in msg
            assert a == 0 or cds[a-1] == 0
            if a:
                score += board[tick][a-1]
            cds = [a if j+1==a else max(0,x-1) for j,x in enumerate(cds)]
        scores.append(score)
    def report(name, t):
        print(name, *(round(x,3) for x in (sum(t)/len(t), sorted(t)[(len(t)*95-1)//100], max(t))))
    print('stress' if stress else 'standard',n,'wins',sum(x>=76 for x in scores),'mean',sum(scores)/n)
    report('first',first)
    report('later',later)
    report('all',first+later)

if __name__ == '__main__':
    rng = Random(int(sys.argv[2]) if len(sys.argv) > 2 else 382)
    n = int(sys.argv[1])
    for stress in (True,False):
        randomplay(stress,n,rng)
    print('steps',40*n,'cpu',time.process_time()-start,'rss KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
