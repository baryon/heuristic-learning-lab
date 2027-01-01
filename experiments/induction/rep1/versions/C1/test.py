from time import process_time, perf_counter
start=process_time()
import random,json,runpy
v0=runpy.run_path("0/policy.py")
v1=runpy.run_path("1/policy.py")
rng=random.Random(390013)
games=json.load(open("feedback.json"))['games']
cpu=[]
steps=0

def count(table,targets,controls):
    hits=0
    for x,t in enumerate(targets):
        d=[abs(z-t) for z in table[7*x:7*x+7]]
        hits+=d[controls[x]]==min(d)
    return hits

def run(seen,targets,pressure,verbose=False):
    global steps
    screen=[]
    for x in range(7):
        for i in range(x*7,x*7+7):
            screen.extend((40+20*seen[i],190,156) if i in seen else (20,35,55))
        screen.extend((40+20*targets[x],158,230))
        screen.extend((255,190,104) if pressure else (186,214,255))
    old=v0['decide'](bytes(screen))[0]
    begin=perf_counter()
    action, reason=v1['decide'](bytes(screen))
    cpu.append(perf_counter()-begin)
    steps+=2
    assert old[:2]==action[:2] and len(json.dumps([action,reason]))<8192
    assert len(action[-1])==7 and all(type(y)==int and 0<=y<=6 for y in action[-1])
    assert all(action[1][i]==z for i,z in seen.items())
    if verbose or old[-1]!=action[-1]:
        rows=v1['possibilities'](seen)
        k0=[count(r,targets,old[-1]) for r in rows]
        k1=[count(r,targets,action[-1]) for r in rows]
        assert all(b>=6 or a<6 for a,b in zip(k0,k1))
        assert sum(b>=6 for b in k1)>sum(a>=6 for a in k0)
        if verbose:
            print('old controls',old[-1],k0,'new',action[-1],k1, 'r[20]',[r[20] for r in rows])
    return old,action

run(dict(games[38]['visible']),[0,0,9,8,0,0,0],True,True)
for pressure in (True,False):
    n=2500
    weights=[int(abs(i//7-3)<=1 and abs(i%7-3)<=1) if pressure else (4-abs(i//7-3))*(4-abs(i%7-3)) for i in range(49)]
    wins=[0,0];scores=[0,0];changed=0;exact=0;unseen=0
    for _ in range(n):
        a,b=rng.choices(v1['BANDS'],k=2)
        table=[min(9,a[s]+b[d]) for s,d in v1['COORDS']]
        w=weights.copy()
        pos=[]
        for _ in range(2):
            j=rng.choices(range(49),weights=w)[0]
            pos.append(j)
            w[j]=0
        pos+=rng.sample([j for j in range(49) if j not in pos],7)
        targets=[rng.randrange(10) for _ in range(7)]
        old,new=run({j:table[j] for j in pos},targets,pressure)
        changed+=new!=old
        exact+=new[1]==table
        unseen+=sum(a==b for a,b in zip(new[1],table))-9
        for i,action in enumerate([old,new]):
            k=count(table,targets,action[-1])
            wins[i]+=k>=6
            scores[i]+=k*100//7
    print('pressure',pressure,n,'exact',exact,'correct',unseen,'changed',changed,'wins',wins,'scores',scores)
print('p95, max (ms)',sorted(cpu)[int(.95*len(cpu))]*1000,max(cpu)*1000)
print('steps',steps,'cpu',process_time()-start)
