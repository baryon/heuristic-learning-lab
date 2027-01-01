from time import process_time, perf_counter
origin=process_time()
import json, random
import policy
history=json.load(open('history.json'))
rng=random.Random(390012)
steps=0
elapsed=[]
def example(table, pressure, horizon):
    global steps
    weights=[int(abs(i//7-3)<=1 and abs(i%7-3)<=1) if pressure else (4-abs(i//7-3))*(4-abs(i%7-3)) for i in range(49)]
    seen=[]
    for _ in range(2):
        j=rng.choices(range(49),weights=weights,k=1)[0]
        seen.append(j)
        weights[j]=0
    seen+=rng.sample([i for i in range(49) if i not in seen],7)
    targets=[rng.randrange(10) for _ in range(7)]
    for n in horizon:
        screen=[]
        for x in range(7):
            for j in range(x*7,x*7+7):
                screen.extend((40+20*table[j],190,156) if j in seen[:n] else (20,35,55))
            screen.extend((40+20*targets[x],158,230))
            screen.extend((255,190,104) if pressure else (186,214,255))
        start=perf_counter()
        result, reason=policy.decide(bytes(screen))
        elapsed.append(perf_counter()-start)
        steps+=1
        p,row,controls=result
        assert type(reason)==str and len(json.dumps([result,reason]))<8192
        assert p==(-3 if n==9 else -2)
        assert len(row)==49 and all(type(z)==int and 0<=z<=9 for z in row)
        assert len(controls)==7 and all(type(y)==int and 0<=y<=6 for y in controls)
        assert all(row[i]==table[i] for i in seen[:n])
    success=0
    for x,t in enumerate(targets):
        delta=[abs(t-z) for z in table[x*7:x*7+7]]
        success+=delta[controls[x]]==min(delta)
    return (int(row==table),sum(a==b for a,b in zip(row,table))-9,int(success>=6),100*success//7)

for pressure in (False,True):
    print('pressure',pressure)
    record=[example(table,pressure,range(2,10)) for table in history]
    print('24 history', [sum(m)/len(m) for m in zip(*record)])
    simulated=[]
    for i in range(500):
        a,b=rng.choices(policy.BANDS,k=2)
        table=[min(9,a[s]+b[d]) for s,d in policy.COORDS]
        simulated.append(example(table,pressure,[9]))
    print('500 simulated', [sum(m)/len(m) for m in zip(*simulated)])
print('timing ms',1000*sorted(elapsed)[int(.95*steps)],1000*max(elapsed))
print('decisions',steps,'cpu',process_time()-origin)
