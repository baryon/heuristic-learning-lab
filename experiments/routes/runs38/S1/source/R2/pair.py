import time
start = time.process_time()
from evaluate import frame,moves
import policy,sys,random,resource
from importlib import util
spec=util.spec_from_file_location('parent','../0/policy.py')
parent=util.module_from_spec(spec)
spec.loader.exec_module(parent)
steps = 0
for stress,count,seed in ((True,int(sys.argv[1]),int(sys.argv[3])),(False,int(sys.argv[2]),int(sys.argv[3])+1)):
    if not count: continue
    rng=random.Random(seed)
    ts=[]
    wins=[0,0]
    total=[0,0]
    plus=minus=0
    for _ in range(count):
        rows=[]
        for t in range(20):
            v=[rng.randrange(1,6)]*4 if stress and rng.randrange(4)==0 else [rng.randrange(1,6) for i in range(4)]
            rows.append([0]+v)
        rows += [[0]*5]*2
        scores=[]
        for i,p in enumerate((parent,policy)):
            p._moves.cache_clear()
            p._tail.cache_clear()
            state=(0,)*4
            score=0
            for t in range(20):
                rgb=frame(stress,state,t,score,rows[t:t+3])
                t0=time.process_time()
                a,why=p.decide(rgb)
                if i: ts.append(1000*(time.process_time()-t0))
                steps+=1
                score+=rows[t][a]
                state=dict(moves(state))[a]
            scores.append(score)
            wins[i]+=score>=76
            total[i]+=score
        plus+=scores[0]<76<=scores[1]
        minus+=scores[1]<76<=scores[0]
    print('stress',stress,'n,seed',count,seed,'wins',wins,'total',total,'gain/loss',plus,minus,'p95,max',sorted(ts)[int(.95*len(ts))],max(ts),flush=True)
print('steps',steps,'cpu',time.process_time()-start,'peak',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
