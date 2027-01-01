import time
start=time.process_time()
import random,itertools,json
parent={}
exec(open('0/policy.py').read(),parent)
import policy
rng=random.Random(39011)
games=json.load(open('feedback.json'))['games']
steps=0
timings=[]

def compare(visible,stress,targets):
    global steps
    d=dict(visible)
    pixels=[]
    for x in range(7):
        for y in range(7):
            j=7*x+y
            pixels.extend((40+20*d[j],190,156) if j in d else (20,35,55))
        pixels.extend((40+20*targets[x],158,230))
        pixels.extend((255,190,104) if stress else (186,214,255))
    rgb=bytes(pixels)
    before=parent['decide'](rgb)
    t=time.perf_counter()
    after=policy.decide(rgb)
    timings.append((time.perf_counter()-t)*1000)
    steps+=2
    assert before[0][:2]==after[0][:2]
    assert all(after[0][1][j]==z for j,z in visible)
    assert len(json.dumps(after))<8192
    assert all(0<=y<=6 for y in after[0][2]) and len(after[0][2])==7
    def hits(table,controls):
        return sum(abs(table[7*x+y]-targets[x])==min(abs(z-targets[x]) for z in table[7*x:7*x+7]) for x,y in enumerate(controls))
    def scores(table):
        return [hits(table,v[0][2]) for v in [before,after]]
    if len(visible)<9:
        assert before==after
    if before[0][2]!=after[0][2]:
        candidates,ok=policy.compatible(d)
        assert ok
        results=[scores(table) for table in candidates]
        assert all(new>=6 or old<6 for old,new in results)
        assert any(new>=6 and old<6 for old,new in results)
    return scores,before[0][2]!=after[0][2]

def targets():
    return [rng.randrange(10) for x in range(7)]

visible=games[0]['visible']
score,change=compare(visible,True,[0,0,0,0,1,0,5])
results=[score(t) for t in policy.compatible(dict(visible))[0]]
print('example',results)
assert results==[[7,6],[5,6]]
for g in games:
    t=targets()
    for k in range(2,10):
        compare(g['visible'][:k],g['mode']=='stress',t)
print('100 feedback sequences with artificial targets verified',steps,flush=True)

def simulated():
    for a,h,s,b,k,t in itertools.product(range(3,10),range(3,7),range(1,4),range(-3,4),range(3,7),range(1,4)):
        yield [min(9,max(0,h-s*abs(x+y-a))+max(0,k-t*abs(x-y-b))) for x in range(7) for y in range(7)]

samples=list(simulated())
for stress in [False,True]:
    data=samples if stress else rng.sample(samples,512)
    changes=0
    results=[]
    for table in data:
        if stress:
            js=(16,17,18,23,24,25,30,31,32)
        else:
            free=list(range(49))
            js=[]
            for m in range(9):
                j,=rng.choices(free,[(4-abs(k//7-3))*(4-abs(k%7-3)) for k in free])
                js.append(j)
                free.remove(j)
        score,change=compare([(j,table[j]) for j in js],stress,targets())
        changes+=int(change)
        results.append(score(table))
    print('stress',stress,len(data),'changes',changes,'previous/new wins, points',[(sum(k>=6 for k in vals),sum(100*k//7 for k in vals)) for vals in zip(*results)],flush=True)
print('steps',steps,'wall ms p95, max',round(sorted(timings)[int(len(timings)*.95)],3),round(max(timings),3))
print('cpu seconds',time.process_time()-start)
