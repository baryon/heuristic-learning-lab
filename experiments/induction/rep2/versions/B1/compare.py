import json,random,time,statistics,sys,types
start=time.process_time()
policy=[types.ModuleType('parent'),types.ModuleType('new')]
for i,m in enumerate(policy): exec(open(str(i)+'/policy.py').read(),m.__dict__)
r=random.Random(94546)
def trial(kind, n):
    global visits
    wc = [(4-abs(j//7-3))*(4-abs(j%7-3)) for j in range(49)]
    if kind:
        wc = [1 if 2<=j//7<=4 and 2<=j%7<=4 else 0 for j in range(49)]
    total=[[0]*6 for _ in policy]
    errors=0
    times=[]
    diff=[0,0]
    for b in range(n):
        c = [r.randint(-3,3) for _ in range(2)]
        m = [r.randint(3,6) for _ in range(2)]
        k = [r.randint(1,3) for _ in range(2)]
        t = [r.randrange(10) for _ in range(7)]
        actual = [min(9,max(0,m[0]-k[0]*abs(x+y-6-c[0]))+max(0,m[1]-k[1]*abs(x-y-c[1]))) for x in range(7) for y in range(7)]
        pixels = bytearray(bytes([20,35,55])*7 + bytes([0,158,230]) + (bytes([255,190,104]) if kind else bytes([186,214,255])))
        pixels *= 7
        for x,z in enumerate(t):
            pixels[27*x+21] = 40+20*z
        w = wc.copy()
        obs = {}
        for p in policy:
            p._pool = []
            p._previous=set()
        for s in range(9):
            j=r.choices(range(49),w)[0]
            w[j]=0
            obs[j]=actual[j]
            u,v=divmod(j,7)
            idx=27*u+3*v
            pixels[idx:idx+3] = bytes([40+actual[j]*20,190,156])
            if s==0:continue
            prior=[]
            for i,p in enumerate(policy):
                before = time.process_time()
                (q, table, a), reason = p.decide(bytes(pixels))
                if i: times.append(time.process_time()-before)
                visits+=1
                assert len(table)==49 and len(a)==7 and all(0<=z<=9 for z in table) and all(0<=y<=6 for y in a)
                assert q==(-1 if s<8 else -3) and all(table[j]==z for j,z in obs.items())
                assert bytes(actual) in p._pool
                if s<8:continue
                hit = sum(abs(actual[x*7+y]-t[x])==min(abs(z-t[x]) for z in actual[7*x:7*x+7]) for x,y in enumerate(a))
                result=[table==actual,sum(a==b for a,b in zip(table,actual))-9,hit>=6,100*hit//7,(hit>=6 or table==actual),len(p._pool)]
                total[i]=[a+b for a,b in zip(total[i],result)]
                if not i: prior=[table,a]
                else:
                    diff[0]+=table!=prior[0]
                    diff[1]+=a!=prior[1]
    print(kind,n,total,diff)
    print("ms mean,p95,max", *(round(1000*v,3) for v in [statistics.mean(times),sorted(times)[int(len(times)*0.95)],max(times)]))
visits = 0
for k in range(2):trial(k,int(sys.argv[1]))
print('steps',visits,'cpu',time.process_time()-start)
