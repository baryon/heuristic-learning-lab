import random
import time
import sys
import math
import importlib.util
import policy as test

def load_old(name):
    spec = importlib.util.spec_from_file_location(name, "0/"+name+".py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

check = load_old("check")
old = load_old("policy")

def run(n,seed):
    rng=random.Random(seed)
    delays=[[] for _ in range(20)]
    other=[[] for _ in range(20)]
    for s in (True,False):
        wins=[0,0]
        sums=[0,0]
        for _ in range(n):
            seq=[(0,)+((rng.randint(1,5),)*4 if s and rng.randrange(4)==0 else
                       tuple(rng.randint(1,5) for _ in range(4))) for _ in range(20)]
            for j,p in enumerate((old,test)):
                check.p=p
                score=check.play(seq,s,other if not j else delays)
                wins[j]+=score>=76
                sums[j]+=score
        print('stress',s,'wins',wins,'sum',sums,flush=True)
    for r in (20,15,10,6,0):
        a=sorted(delays[r-1] if r else sum(delays,[]))
        print('remaining',r,'ms avg/p95/max',*[round(1000*x,3) for x in (sum(a)/len(a),a[math.ceil(.95*len(a))-1],a[-1])])
    print('sim_steps',n*80,'cpu',time.process_time())
if __name__ == '__main__':
    run(int(sys.argv[1]),int(sys.argv[2]))
