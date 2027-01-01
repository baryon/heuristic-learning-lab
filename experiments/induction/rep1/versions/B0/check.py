import time
begin=time.process_time()
import json
import random
import policy
r=random.Random(39010)
print('script test only. Seed=39010')
history=json.load(open('history.json'))
latency=[]
steps=0

def position_plan(stress):
    free=[j for j in range(49) if not stress or (2<=j//7<=4 and 2<=j%7<=4)]
    picked=[]
    for i in range(9):
        w=[1 if stress else (4-abs(j//7-3))*(4-abs(j%7-3)) for j in free]
        j,=r.choices(free,w)
        free.remove(j)
        picked.append(j)
    return picked

def simulated():
    a,b=r.randint(3,9),r.randint(-3,3)
    h,k=r.randint(3,6),r.randint(3,6)
    s,t=r.randint(1,3),r.randint(1,3)
    return [min(9,max(0,h-s*abs(x+y-a))+max(0,k-t*abs(x-y-b))) for x in range(7) for y in range(7)]

def run(table,stress):
    global steps
    positions=position_plan(stress)
    targets=[r.randint(0,9) for x in range(7)]
    for m in range(2,10):
        pixels=[]
        for x in range(7):
            for y in range(7):
                j=7*x+y
                pixels.extend((40+20*table[j],190,156) if j in positions[:m] else (20,35,55))
            pixels.extend((40+20*targets[x],158,230))
            pixels.extend((255,190,104) if stress else (186,214,255))
        rgb=bytes(pixels)
        t0=time.perf_counter()
        action,reason=policy.decide(rgb)
        latency.append(1000*(time.perf_counter()-t0))
        steps+=1
        p,guess,controls=action
        assert p==(-3 if m==9 else -1)
        assert len(guess)==49 and len(controls)==7
        assert all(0<=z<=9 for z in guess) and all(0<=y<=6 for y in controls)
        assert all(guess[j]==table[j] for j in positions[:m])
        assert len(json.dumps([action,reason]))<8192
        assert '失配' not in reason
    matches=sum(u==v for u,v in zip(table,guess))-9
    k=sum(abs(table[7*x+y]-targets[x])==min(abs(z-targets[x]) for z in table[7*x:7*x+7]) for x,y in enumerate(controls))
    return [matches==40,matches,k>=6,k*100//7]

for stress in (False,True):
    for label,data in [('history',history),('hypothesis',[simulated() for _ in range(256)])]:
        outcomes=[run(table,stress) for table in data]
        print('stress',stress,label,len(data),'exact, unseen, win, avg score',*[round(sum(vals)/len(vals),4) for vals in zip(*outcomes)],flush=True)
print('steps',steps,'wall ms p95, max',round(sorted(latency)[int(len(latency)*.95)],3),round(max(latency),3))
print('cpu seconds',time.process_time()-begin)
