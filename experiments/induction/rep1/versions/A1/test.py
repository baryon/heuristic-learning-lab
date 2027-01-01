import time, random, json, sys, os
sys.path.insert(0,os.path.dirname(__file__))
begin=time.process_time()
scope={'__builtins__': {'abs': abs, 'max': max, 'min': min, 'range': range, 'len': len}}
exec(open("1/policy.py").read(),scope)
decide=scope["decide"]
rng=random.Random(393911)
def fresh():
    def slope():
        h=rng.randint(3,6)
        p=rng.randint(-3,3)
        s=rng.randint(1,3)
        return lambda q:max(0,h-s*abs(q-p))
    a,b = slope(),slope()
    return [min(9,a(x+y-6)+b(x-y)) for x in range(7) for y in range(7)]
def pixels(tab,known,goals,stress):
    out = []
    for x in range(7):
        for y in range(7):
            j=x*7+y
            out.extend((40+20*tab[j],190,156) if j in known else (20,35,55))
        out.extend((40+20*goals[x],158,230))
        out.extend((255,190,104) if stress else (186,214,255))
    return bytes(out)
timings=[]
feedback=json.load(open('feedback.json'))['games']
for gid,g in enumerate(feedback):
    tab=[0]*49
    known=[]
    for j,v in g['visible']:
        known.append(j)
        tab[j]=v
    frm=pixels(tab,known,[0]*7,g['mode']=='stress')
    start=time.process_time()
    (probe,prediction,controls), message=decide(frm)
    timings.append(time.process_time()-start)
    if gid==0:print('first feedback probe',probe,'prediction at 37',prediction[37])
    assert probe not in known and 0<=probe<49 and all(prediction[j]==tab[j] for j in known)
    assert len(controls)==7 and len(prediction)==49
print('opening checks passed',len(feedback))
def run(tab, stress, arbitrary):
    weights = [int(2<=x<=4 and 2<=y<=4) if stress else (4-abs(x-3))*(4-abs(y-3)) for x in range(7) for y in range(7)]
    known = []
    for _ in range(2):
        j=rng.choices(range(49),weights)[0]
        known.append(j)
        weights[j]=0
    goals=[rng.randrange(10) for _ in range(7)]
    for k in range(8):
        rgb=pixels(tab,known,goals,stress)
        t=time.process_time()
        (probe,prediction,controls),reason=decide(rgb)
        timings.append(time.process_time()-t)
        assert len(prediction)==49 and all(type(v)==int and 0<=v<=9 for v in prediction)
        assert all(prediction[j]==tab[j] for j in known)
        assert len(controls)==7 and all(type(y)==int and 0<=y<=6 for y in controls)
        assert len(json.dumps([[probe,prediction,controls],reason])) <8192
        if k<7:
            assert probe not in known and 0<=probe<49
            known.append(rng.choice([j for j in range(49) if j not in known]) if arbitrary else probe)
        else:
            assert probe==-3
    matches=sum(v==w for v,w in zip(tab,prediction))-9
    rows=sum(abs(tab[7*x+y]-goals[x])==min(abs(v-goals[x]) for v in tab[7*x:7*x+7]) for x,y in enumerate(controls))
    return [int(matches==40),matches,int(rows>=6),100*rows//7]
for stress in [False,True]:
    for name,data in [('history',json.load(open('history.json'))),('synth',[fresh() for _ in range(400)]),('off_path',[fresh() for _ in range(10)])]:
        reports=[run(t,stress,name=='off_path') for t in data]
        print('stress',stress,name,'N',len(data),'sums',[sum(col) for col in zip(*reports)])
timings.sort()
print('steps',len(timings),'max_ms',timings[-1]*1000,'P95_ms',timings[int(.95*len(timings))]*1000,'cpu_seconds',time.process_time()-begin)
