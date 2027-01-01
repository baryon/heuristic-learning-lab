import json,random,time,statistics,sys
import policy as p
start=time.process_time()
r=random.Random(3452)
def test(kind, n=200):
    global visits
    wc = [1 if kind else (4-abs(j//7-3))*(4-abs(j%7-3)) for j in range(49)]
    if kind:
        wc = [1 if 2<=j//7<=4 and 2<=j%7<=4 else 0 for j in range(49)]
    nwin = exact = score = count = 0
    times = []
    allp = []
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
            before = time.process_time()
            (q, table, a), reason = p.decide(bytes(pixels))
            times.append(time.process_time()-before)
            visits+=1
            assert len(table)==49 and len(a)==7 and all(0<=z<=9 for z in table) and all(0<=y<=6 for y in a)
            assert q==(-1 if s<8 else -3) and all(table[j]==z for j,z in obs.items())
            assert bytes(actual) in p._pool
        hit = sum(abs(actual[x*7+y]-t[x])==min(abs(z-t[x]) for z in actual[7*x:7*x+7]) for x,y in enumerate(a))
        nwin += hit >=6
        score+=hit*100//7
        count += sum(a==b for a,b in zip(table,actual))-9
        exact += table==actual
        allp.append(len(p._pool))
    print(kind,n,exact,count/n,nwin,score/n,round(statistics.mean(allp),2))
    print("ms mean,p95,max", *(round(1000*v,3) for v in [statistics.mean(times),sorted(times)[int(len(times)*0.95)],max(times)]))
visits = 0
for k in range(2):
    test(k,int(sys.argv[1]))
print('steps',visits,'cpu',time.process_time()-start)
