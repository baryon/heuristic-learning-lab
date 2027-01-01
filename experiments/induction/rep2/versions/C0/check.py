import json, random, time, policy
start=time.process_time()
tables=json.load(open('history.json'))
for t in tables:
    assert policy._candidates(list(enumerate(t)))=={tuple(t):1}
print('covered',len(tables))
rng=random.Random(432901)
def make():
    p,q=rng.randint(3,9),rng.randint(-3,3)
    a,b=rng.randint(3,6),rng.randint(3,6)
    m,n=rng.randint(1,3),rng.randint(1,3)
    return [min(9,max(0,a-m*abs(x+y-p))+max(0,b-n*abs(x-y-q))) for x in range(7) for y in range(7)]
def play(stress,t):
    targets=[rng.randrange(10) for x in range(7)]
    rgb=bytearray(189)
    keys=[]
    weights=[]
    for x in range(7):
        r=27*x
        rgb[r:r+27]=bytes([20,35,55]*7+[40+20*targets[x],158,230]+([255,190,104] if stress else [186,214,255]))
        for y in range(7):
            keys.append(7*x+y)
            weights.append(int(2<=x<=4 and 2<=y<=4) if stress else (4-abs(x-3))*(4-abs(y-3)))
    known=[]
    for k in range(9):
        j=rng.choices(keys,weights=weights if k<2 else None)[0]
        idx=keys.index(j)
        keys.pop(idx)
        weights.pop(idx)
        known.append(j)
        r=27*(j//7)+3*(j%7)
        rgb[r:r+3]=bytes([40+20*t[j],190,156])
        if not k:continue
        t0=time.process_time()
        (probe,pred,ctrl),msg=policy.decide(bytes(rgb))
        durations.append(time.process_time()-t0)
        assert len(pred)==49 and len(ctrl)==7 and probe==(-3 if k==8 else -2) and msg
        assert all(0<=z<10 for z in pred) and all(0<=y<7 for y in ctrl)
        assert all(pred[i]==t[i] for i in known)
    correct=sum(pred[i]==t[i] for i in keys)
    hits=sum(abs(t[7*x+ctrl[x]]-target)==min(abs(z-target) for z in t[7*x:7*x+7]) for x,target in enumerate(targets))
    return int(correct==40),correct,int(hits>=6),100*hits//7
durations=[]
for s in [0,1]:
    n=200
    res=[play(s,make()) for _ in range(n)]
    print('stress',s,'games',n,'averages',[sum(x)/n for x in zip(*res)])
print('steps',len(durations),'p95',sorted(durations)[int(.95*len(durations))],'max',max(durations),'cpu',time.process_time()-start)
