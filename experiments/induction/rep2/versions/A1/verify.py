import math,json,random,time,itertools
from pathlib import Path
start=time.process_time()
code=compile(Path('1/policy.py').read_text(),'policy.py','exec')
rng=random.Random(390121)
history=json.load(open('history.json'))
def simulated():
    a,b,c=rng.randint(3,6),rng.randint(1,3),rng.randint(3,9)
    h,k,m=rng.randint(3,6),rng.randint(1,3),rng.randint(-3,3)
    return [min(9,max(0,a-b*abs(x+y-c))+max(0,h-k*abs(x-y-m))) for x in range(7) for y in range(7)]
def test(t,pressure):
    ns={'__builtins__':{'range':range,'len':len}}
    exec(code,ns)
    targets=[rng.randrange(10) for _ in range(7)]
    weights=[int(2<=x<=4 and 2<=y<=4) if pressure else (4-abs(x-3))*(4-abs(y-3)) for x in range(7) for y in range(7)]
    known=[]
    for _ in range(2):
        j=rng.choices(range(49),weights=weights)[0]
        weights[j]=0
        known.append(j)
    durations=[]
    sizes=[]
    for step in range(8):
        rgb=[]
        for x in range(7):
            for j in range(7*x,7*x+7):
                rgb.extend((40+20*t[j],190,156) if j in known else (20,35,55))
            rgb.extend((40+20*targets[x],158,230))
            rgb.extend((255,190,104) if pressure else (186,214,255))
        begin=time.process_time()
        (p,est,controls),reason=ns['decide'](bytes(rgb))
        durations.append(time.process_time()-begin)
        sizes.append(int(reason.partition('得')[2].partition('种')[0]))
        assert sizes[-1]>0 and len(json.dumps([[p,est,controls],reason]))<8192
        assert len(est)==49 and len(controls)==7 and all(0<=z<=9 for z in est) and all(0<=z<=6 for z in controls)
        assert all(t[j]==est[j] for j in known)
        if step<7:
            assert p not in known and 0<=p<=48
            known.append(p)
        else:assert p==-3
    errors=sum(a!=b for a,b in zip(est,t))
    wins=sum(abs(t[7*x+v]-targets[x])==min(abs(z-targets[x]) for z in t[7*x:7*x+7]) for x,v in enumerate(controls))
    if errors or sizes[-1]>1:print('ambiguous',pressure,known,sizes,errors,wins,t)
    return (int(errors==0),40-errors,int(wins>=6),wins*100//7,sizes[-1],durations)
rows=[]
for origin,pop in [('retired',history),('analytic',[simulated() for _ in range(512)])]:
    for pressure in (0,1):
        results=[test(t,pressure) for t in pop]
        rows.extend(results)
        print(origin,pressure,len(results),[sum(r[i] for r in results) for i in range(5)])
ds=sorted(itertools.chain.from_iterable(r[-1] for r in rows))
print('decisions',len(ds),'p95',ds[math.ceil(.95*len(ds))-1],'max',ds[-1],'CPU',time.process_time()-start)
