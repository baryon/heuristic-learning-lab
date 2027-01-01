"""对公开分布合成的局检查各帧实际成本。"""
import time
s=time.process_time()
import policy, random
rng=random.Random(13163)
steps=0
try:
    for stress in (True, False):
        draws=[(0,)+((rng.randint(1,5),)*4 if stress and rng.randrange(4)==0 else tuple(rng.randint(1,5) for _ in range(4))) for i in range(20)]
        cd=(0,0,0,0)
        need=76
        for t in range(20):
            a=time.process_time()
            act=policy.choose(cd,draws[t:t+3],20-t,need,stress)
            steps+=1
            dt=time.process_time()-a
            cd=dict(policy.moves(cd))[act]
            need-=draws[t][act]
            print(t,round(1000*dt,2),policy.mean.cache_info().currsize,policy.goal.cache_info().currsize)
finally:
    print('sim_steps',steps,'cpu',time.process_time()-s)
