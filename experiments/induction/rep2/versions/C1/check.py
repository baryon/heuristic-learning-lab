import time, random, json, policy
from pathlib import Path
start=time.process_time()
parent={}
exec(Path('0/policy.py').read_text(),parent)
steps=0
times=[]
def pack(stress, seen, target):
    frame=bytearray(189)
    for x in range(7):
        r=27*x
        frame[r:r+27]=bytes([20,35,55]*7+[40+20*target[x],158,230]+([255,190,104] if stress else [186,214,255]))
    for j,z in seen:
        r=27*(j//7)+3*(j%7)
        frame[r:r+3]=bytes([40+20*z,190,156])
    return bytes(frame)
def run(parent_v,rgb):
    global steps
    steps+=1
    start=time.process_time()
    ret=(parent['decide'] if parent_v else policy.decide)(rgb)
    if not parent_v:times.append(time.process_time()-start)
    return ret[0]
def hits(t,ctrl,targets):
    return sum(abs(t[7*x+ctrl[x]]-target)==min(abs(z-target) for z in t[7*x:7*x+7]) for x,target in enumerate(targets))
def witness():
    vis=[[18,1],[32,1],[27,0],[15,6],[39,2],[34,0],[20,0],[1,2]]
    t=[4]*7
    rgb=pack(True,vis,t)
    candidates=policy._candidates(vis)
    for v in (True,False):
        _,pred,ctrl=run(v,rgb)
        print('parent' if v else 'revision','pred[36]',pred[36],'control',ctrl,'hits',[hits(table,ctrl,t) for table in candidates])
        assert v or min(hits(table,ctrl,t) for table in candidates)>=6
witness()
rng=random.Random(65581)
def play(stress,full):
    p,q=rng.randint(3,9),rng.randint(-3,3)
    a,b=rng.randint(3,6),rng.randint(3,6)
    m,n=rng.randint(1,3),rng.randint(1,3)
    t=[min(9,max(0,a-m*abs(x+y-p))+max(0,b-n*abs(x-y-q))) for x in range(7) for y in range(7)]
    targets=[rng.randrange(10) for x in range(7)]
    keys=list(range(49))
    weights=[int(2<=x<=4 and 2<=y<=4) if stress else (4-abs(x-3))*(4-abs(y-3)) for x in range(7) for y in range(7)]
    known=[]
    for k in range(9):
        j=rng.choices(keys,weights=weights if k<2 else None)[0]
        idx=keys.index(j)
        keys.pop(idx)
        weights.pop(idx)
        known.append((j,t[j]))
        if k==0 or not full and k<8:continue
        frame=pack(stress,known,targets)
        probe,pred,first=run(True,frame)
        probe1,pred1,second=run(False,frame)
        assert probe==probe1==(-3 if k==8 else -2)
        assert pred==pred1 and len(pred)==49 and len(second)==7 and all(0<=y<7 for y in second)
        assert all(pred[i]==v for i,v in known)
        if first!=second:
            for candidate in policy._candidates(known):
                assert hits(candidate,first,targets)<6 or hits(candidate,second,targets)>=6
    correct=sum(pred[i]==t[i] for i in keys)
    h0=hits(t,first,targets)
    h1=hits(t,second,targets)
    assert h0<6 or h1>=6
    return [int(correct==40),correct,int(h0>=6),int(h1>=6),100*h0//7,100*h1//7,int(first!=second)]
for stress in [True,False]:
    n=2500
    samples=[play(stress,i<200) for i in range(n)]
    print('stress',stress,'games',n,'exact, unseen, old wins, new wins, old points, new points, changed',list(map(sum,zip(*samples))))
print('simulated',steps,'revision p95',sorted(times)[int(.95*len(times))],'max',max(times),'seconds',time.process_time()-start)
